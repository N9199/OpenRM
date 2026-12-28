"""Compile the dated Centro extract independently of Costanera's local evidence."""
import gzip
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from pyproj import Transformer
import shapely as s

import aerial
import field
import roof_forms
import surface_review
import levels
import structures
import sections
import details
from envelope import compile_plan
from streets import audit, bars, partition, width

root=Path(__file__).resolve().parents[2]
folder=root/"data/centro"
out=Path(__file__).parent/"generated/centro"
out.mkdir(parents=True,exist_ok=True)
data=json.loads(gzip.decompress((folder/"observations.json.gz").read_bytes()))
area=data["area"]
assert area==json.loads((folder/"area.json").read_bytes())
assert data["source"]+"  261225.osm.pbf" in (root/"core/walk.sha256").read_text().splitlines()
r=area["radius"]
extent=s.box(-r,-r,r,r)
east,north=area["origin"]
base={"release":area["release"],"source":data["source"],"id":area["id"]}
scene=dict(area,source=data["source"],version=1,buildings=[],ground=[])
nav=dict(area,version=1,model="GEDTM30",decks=[],bank=[],canals=[],crossings=[],stairs=[],metro=[],widths={})
tags={}
decisions={}
shapes={k:[] for k in ("road","major","walk","bridge","park","river","zebra","steps","cycle")}
pedestrian={"footway","living_street","steps","pedestrian","path","cycleway"}
skip={"construction","proposed","elevator","corridor","platform"}

def save(name,value):
    (out/(name+".json")).write_text(json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False))

def dm(points):
    return np.rint(np.array(points)*10).astype(int).tolist()

def parse(value,scale,limit):
    if value and re.fullmatch(r"\d+(?:\.\d+)?(?:\s*m)?" if scale==1000 else r"\d+",value):
        n=round(float(value.rstrip("m "))*scale)
        if 0<n<=limit:return n
    return None

def polygons(geom):
    return [p for p in s.get_parts(geom) if p.geom_type=="Polygon" and p.area>0.01]

omitted=[]
for i,version,t,p,refs in data["ways"]:
    closed=refs[0]==refs[-1] and len(p)>3
    if i in sections.PASSAGES or i in sections.MULTI:
        w=3.2 if i in sections.MULTI else sections.PASSAGES[i][2]
        shapes["road"].append(s.LineString(p).buffer(w/2))
        tags[i]=dict(t,version=version)
        scene["ground"].append(["road",dm(p),i])
        continue
    if i in levels.TUNNELS:
        tags[i]=dict(t,version=version)
        scene["ground"].append(["walk" if t["highway"]=="footway" else "road",dm(p),i])
        continue
    if t.get("location")=="underground" or t.get("tunnel","no")!="no" or t.get("indoor")=="yes":
        continue
    part=t.get("building:part","no")!="no"
    if closed and (part or t.get("building","no")!="no"):
        if t.get("building") in ("construction","roof","ruins") or t.get("building:part")=="roof":
            continue
        parts=polygons(s.make_valid(s.Polygon(p)).intersection(extent))
        if len(parts)!=1 or parts[0].interiors:
            omitted.append(i)
            continue
        ring=dm(parts[0].exterior.coords[:-1])
        if len(set(map(tuple,ring)))<3:continue
        scene["buildings"].append([i,t.get("name",""),parse(t.get("height"),1000,600000),
            parse(t.get("building:levels"),1,150),ring,int(part)])
        continue
    if closed and i in (829530211,39925560):
        poly=s.Polygon(p)
        assert poly.is_valid
        tags[i]=dict(t,version=version)
        if i==829530211:
            assert t.get("man_made")=="bridge" and t.get("amenity")=="theatre"
            theatre=poly
            shapes["bridge"].append(poly)
        else:
            assert t.get("natural")=="water" and t.get("amenity")=="fountain"
            basin=poly
            nav["basins"]=[p]
        continue
    h=t.get("highway")
    if t.get("waterway")=="river":k="river"
    elif h and h not in skip:
        if t.get("bridge","no")!="no":k="bridge"
        elif h=="cycleway":k="cycle"
        elif h in pedestrian:k="walk"
        elif h.split("_")[0] in ("motorway","trunk","primary","secondary"):k="major"
        else:k="road"
    elif closed and (t.get("leisure") in ("park","garden") or t.get("landuse") in ("grass","forest","recreation_ground") or t.get("natural") in ("wood","scrub","grassland")):
        k="park"
    else:continue
    tags[i]=dict(t,version=version)
    if closed and (k=="park" or t.get("area")=="yes"):
        for poly in polygons(s.make_valid(s.Polygon(p)).intersection(extent)):
            shapes[k].append(poly)
            scene["ground"].append([k,dm(poly.exterior.coords[:-1]),i])
        continue
    for line in s.get_parts(s.LineString(p).intersection(extent)):
        if line.geom_type!="LineString" or line.length<0.2:continue
        scene["ground"].append([k,dm(line.coords),i])
        if i in levels.UPPER or i in structures.SPANS:continue
        if k=="river":
            shapes[k].append(line.buffer(15))
            continue
        if k in ("major","road","bridge"):
            w,reason=width(t,"walk" if h in pedestrian else k)
            if reason=="class" and h=="service":w=3.6
            decisions[i]=[w,reason]
            nav["widths"][i]=w
        else:w=2.3
        if t.get("crossing") in ("marked","zebra") and k=="walk":
            shapes["zebra"].extend(bars(line))
        if h=="steps":
            nav["stairs"].append(list(line.coords))
            shapes["steps"].extend(bars(line))
        shapes[k].append(line.buffer(w/2,cap_style="round",quad_segs=2,join_style="bevel"))

river=s.union_all(shapes.pop("river")).intersection(extent)
land=extent.difference(river)
areas={k:s.union_all(v).intersection(extent if k=="bridge" else land) for k,v in shapes.items()}
metrics=partition(areas,land,s.Polygon())
areas["steps"]=areas["steps"].intersection(areas["walk"])
areas["cycle"]=areas["cycle"].difference(areas["road"].union(areas["major"]))
report=audit(scene,areas,metrics,decisions)
report["omitted_footprints"]=omitted
save("review",report)
save("tags",tags)
plan=compile_plan(scene)
nav["channels"]=[list(p.exterior.coords) for p in polygons(river)]
nav["spans"]=[list(p.exterior.coords) for p in polygons(areas["bridge"]) if p.intersects(river)]
assert nav["channels"] and nav["spans"]
objects=[]
points=[]
for i,v,t,p in data["points"]:
    for a,b in t.items():
        if a+":"+b in {"natural:tree","amenity:bench","highway:street_lamp","amenity:bicycle_parking","amenity:waste_basket"}:
            objects.append([i,v,a+":"+b,*p])
    if t.get("railway")=="subway_entrance":kind="metro"
    elif t.get("highway")=="bus_stop" or (t.get("public_transport")=="platform" and t.get("bus")=="yes"):kind="bus"
    else:continue
    points.append(dict(id=i,version=v,x=p[0],z=p[1],kind=kind,tags=t))
# Direct memberships in reviewed Metro stop areas only. An elevator inside
# a nearby building or wheelchair=yes alone does not establish a connection.
lifts=json.loads((folder/"lifts.json").read_bytes())
assert lifts["source"]==data["source"]
metro_sites={6345237,7732951,6345301,6354084,6364002,6364011}
by_id={point["id"]:point for point in points}
for feature in lifts["features"]:
    if feature["area"]!="centro" or feature["type"]!="n":continue
    sites=[s for s in feature["sites"] if s["id"] in metro_sites and s["tags"].get("public_transport")=="stop_area"]
    if not sites:continue
    i=feature["id"]
    if i not in by_id:
        x,z=feature["path"][0]
        point=dict(id=i,version=feature["version"],kind="metro",x=x,z=z,tags=feature["tags"])
        points.append(point)
        by_id[i]=point
    assert by_id[i]["version"]==feature["version"]
    by_id[i]["sites"]=[[s["id"],s["version"],s["tags"]["name"]] for s in sites]
# Keep raster hypotheses separate from OSM nodes, routing and collisions.
fau=json.loads((folder/"fau.json").read_text())
assert fau["origin"]==area["origin"] and fau["archive"]==data["source"]
fau=aerial.reviewed(folder,fau)
review=surface_review.read(folder,fau)
roof_forms.attach(plan,scene["buildings"],review.get("roofs"))
court=s.Polygon(fau["forecourt"])
if "apron" in fau:
    apron=s.Polygon(fau["apron"])
    assert apron.is_valid and extent.contains(apron)
    court=court.union(apron)
assert court.is_valid and extent.contains(court)
blocked=s.union_all([s.Polygon(np.asarray(b[4])/10).buffer(.2) for b in scene["buildings"]
                     if s.Polygon(np.asarray(b[4])/10).intersects(court.buffer(1))])
paving=court.difference(blocked.union(s.union_all(list(areas.values()))))
fau["added_m2"]=round(paving.area,1)
print("FAU",fau["added_m2"],"m² additional paving",len(fau.get("patches",[])),"new patches")
save("street",dict(base,observations=objects,aerial=fau))
print("buildings, ground, objects, transit",len(scene["buildings"]),len(scene["ground"]),len(objects),len(points),flush=True)
# Viewpoint anchors, separate from any claim of surveyed street access.
scene["starts"]=[[1,"Santa Lucía",-474,553,2.8],[2,"Lastarria",-278,417,0.04],
                 [3,"Bellas Artes",-462,-68,-0.23],[4,"Baquedano",354,70,1.6],
                 [5,"Bellavista",230,-223,-0.15]]
save("scene",scene)

# Interpolate the native raster in geographic coordinates, then make a common
# 20 m triangular surface. All layers sample the same planes at their vertices.
dem=json.loads((folder/"elevation.json").read_bytes())
raw=np.asarray(dem["values"])
a,_,c,_,e,f,*_=dem["transform"]
grid=np.arange(-r,r+1,20)
x,z=np.meshgrid(grid,grid)
lon,lat=Transformer.from_crs(32719,4326,always_xy=True).transform(east+x,north-z)
u,v=(lon-c)/a-0.5,(lat-f)/e-0.5
assert u.min()>0 and u.max()<raw.shape[1]-1 and v.min()>0 and v.max()<raw.shape[0]-1
i,j=u.astype(int),v.astype(int)
def row(m):return raw[m,i]*(1-u+i)+raw[m,i+1]*(u-i)
height=row(j)*(1-v+j)+row(j+1)*(v-j)-area["datum"]
assert np.isfinite(height).all() and height.min()>-50 and height.max()<400

def grade(xy):
    u,v=((xy+r)/20).T
    i,j=[np.clip(q.astype(int),0,len(grid)-2) for q in (u,v)]
    u,v=u-i,v-j
    low=height[j,i]*(1-u-v)+height[j,i+1]*u+height[j+1,i]*v
    high=height[j+1,i+1]*(u+v-1)+height[j,i+1]*(1-v)+height[j+1,i]*(1-u)
    return np.where(u+v<=1,low,high)

grid5=np.arange(-r,r+1,5)
grade(np.stack(np.meshgrid(grid5,grid5),axis=-1).reshape(-1,2)).astype("<f4").tofile(out/"GEDTM30.heights")
xy=np.stack([x,z],axis=-1)
corners=np.stack([xy[:-1,:-1],xy[:-1,1:],xy[1:,:-1],xy[1:,1:]],axis=2).reshape(-1,4,2)
cells=s.polygons(corners[:,[0,1,2,3,2,1]].reshape(-1,3,2))
index=s.STRtree(cells)
def surface(shape):
    parts=np.array(polygons(shape),dtype=object)
    a,b=index.query(parts,predicate="intersects")
    fragments=s.intersection(parts[a],cells[b])
    faces=s.get_parts(s.constrained_delaunay_triangles(fragments[s.area(fragments)>1e-7]))
    return s.get_coordinates(faces).reshape(-1,4,2)[:,:3].reshape(-1,2)

ranges=[]
stream=[]
def emit(k,xyz,color):
    faces=xyz.reshape(-1,9)
    if not len(faces):return
    rgb=(np.array(list(bytes.fromhex(color)))/255)**2.2
    stream.append(np.column_stack([faces,np.tile(rgb,(len(faces),1))]))
    ranges.append([k,len(faces)])
def vertices(xy,y):return np.column_stack([xy[:,0],y,xy[:,1]])
def wet(xy):return 6.5+xy[:,0]*0.009
p=surface(river)
emit("bed",vertices(p,wet(p)-0.4),"b49a76")
emit("water",vertices(p,wet(p)),"298e9f")
rim=river.boundary.difference(extent.boundary)
for_wall=s.get_parts(s.intersection(rim,cells[index.query(rim)]))
edges=np.array([pair for edge in for_wall if edge.geom_type=="LineString"
                for pair in zip(edge.coords,edge.coords[1:])]).reshape(-1,2)
assert np.min(grade(edges)-wet(edges))>1.5
top=vertices(edges,grade(edges))
bottom=vertices(edges,wet(edges)-0.4)
emit("wall",np.stack([top[::2],top[1::2],bottom[1::2],top[::2],bottom[1::2],bottom[::2]],axis=1),"ae906d")
# Theatre roof and basin are trial surfaces on the original OSM outlines.
# Keep the theatre deck passable. No guessed room interiors or opening hours.
def side_faces(shape,top,bottom,kind,color):
    ring=np.array(shape.exterior.coords)
    hi=vertices(ring,top(ring))
    lo=vertices(ring,bottom(ring))
    emit(kind,np.stack([hi[:-1],hi[1:],lo[1:],hi[:-1],lo[1:],lo[:-1]],axis=1),color)

def flat(h):
    return lambda p:np.full(len(p),h)

roof=theatre.buffer(-.35)
xy=surface(roof)
roof_y=float(grade(xy).max())+4.2
emit("theatre",vertices(xy,flat(roof_y)(xy)),"b3c5be")
side_faces(roof,flat(roof_y),flat(roof_y-.48),"theatre","45605d")
for a,b in zip(roof.exterior.coords,list(roof.exterior.coords)[1:]):
    if s.Point(a).distance(s.Point(b))<6:continue
    edge=s.LineString([a,b])
    for d in np.arange(1,edge.length-.4,6):
        side_faces(edge.interpolate(d).buffer(.14,quad_segs=2),flat(roof_y-.4),grade,"theatre","516466")

inner=basin.buffer(-.38)
xy=surface(basin)
lip=float(grade(xy).max())+.38
for shape,h,kind,color in [(inner,lip-.12,"basin","458e92"),(basin.difference(inner),lip,"rim","c4b8a5")]:
    q=surface(shape)
    emit(kind,vertices(q,flat(h)(q)),color)
side_faces(basin,flat(lip),lambda p:grade(p)-.6,"rim","a29684")
side_faces(inner,flat(lip),flat(lip-.14),"rim","847664")
records=sections.interpret(data,scene)
sections.compile_sections(records,scene,plan,nav,grade,surface)
holes=levels.build(data,scene,nav,grade,emit,vertices,surface,records,areas["major"].union(areas["road"]))
details.build(folder,data,plan,nav,areas,holes,grade,surface,vertices,emit)
holes=holes.union(field.build(folder,data,scene,plan,nav,grade,surface,vertices,emit,side_faces,flat))
trial=json.loads((folder/"temporal.json").read_text())
assert trial["archive"]==data["source"]
plan["temporal"]=trial["metres"]
save("shell",plan)
structures.build(records,scene,extent,grade,surface,emit,vertices,side_faces,flat)
# A single surface per hillside avoids depth ties even at distant viewpoints.
areas["land"]=land.difference(areas["park"])
for kind in ("land","park","walk","steps","road","major","cycle","zebra"):
    areas[kind]=areas[kind].difference(holes)
for m in nav["metro"]:
    point=next(p for p in points if p["id"]==m["node"])
    point["stairs"]=dict(way=m["way"],version=tags[m["way"]]["version"])
save("transit",dict(base,points=points))
print("linked entrances",len(nav["metro"]),"routes",len(nav["routes"]),flush=True)
for k,color,lift in [("land","e1d9c5",0),("park","91b67d",0),("road","9aabb1",0.12),
                     ("major","788b98",0.12),("walk","f9edd4",0.18),("cycle","bb7961",0.2),
                     ("steps","b3956f",0.23),("zebra","ffffff",0.21),("bridge","8d979f",0.27)]:
    p=surface(areas[k])
    if k=="bridge":assert np.min(grade(p)+lift-wet(p))>1.5
    emit(k,vertices(p,grade(p)+lift),color)
q=surface(paving.difference(holes))
emit("forecourt",vertices(q,grade(q)+.08),"ada99f")
for kind,color,shape in roof_forms.ground(review.get("ground"),areas,paving,scene["buildings"],holes):
    q=surface(shape)
    emit("forecourt",vertices(q,grade(q)+.08),color)
result=np.concatenate(stream).astype("<f4")
assert np.isfinite(result).all()
result.tofile(out/"GEDTM30.bin")
save("GEDTM30",dict(base,side=len(grid5),triangles=len(result),ranges=ranges))
save("GEDTM30.nav",nav)
print("triangles",ranges,flush=True)
