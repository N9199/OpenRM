"""Compile optional local terrain surfaces. Run from OpenRM with the elevation pack."""

import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pyproj
import rasterio
import shapely as s

here = Path(__file__).resolve().parent
source = Path(sys.argv[1])
for item in (source / "SHA256SUMS").read_text().splitlines():
    digest, filename = item.split()
    assert hashlib.sha256((source / filename).read_bytes()).hexdigest() == digest
scene = json.loads((here.parents[1] / "data/costanera/scene.json").read_text())
assert scene["release"] == "2026-12-25" and scene["origin"] == [350670, 6301153]
ground = [(k, np.asarray(p) * 0.1, i) for k, p, i in scene["ground"]]
(river,) = [s.LineString(p) for k, p, i in ground if k == "river"]
with gzip.open(here.parents[1]/"data/costanera/surface.ndjson.gz") as f:
    tags = {i:t for i,t,_ in map(json.loads,f)}
viaducts = {i:s.LineString(p) for k,p,i in ground if k=="walk" and tags[i].get("bridge")=="viaduct"}
stairs = {i:s.LineString(p) for k,p,i in ground if k=="walk" and tags[i].get("highway")=="steps"}
extent = s.box(-750, -750, 750, 750)
zero = 612.0
nc = source / "Kimen-NC"
profiles = {
    k: np.loadtxt(nc / (k + ".csv"), delimiter=",", skiprows=1).T
    for k in ("bed", "south", "north")
}
with (nc / "bridges.csv").open() as f:
    labels = {r["bridge"]: r for r in csv.DictReader(f)}
# Candidate correspondences by crossing order and name, not authoritative way IDs.
matches = {23476839: "Los Leones", 20946920: "Suecia", 14810222: "Padre Letelier"}
bridges = {
    i: s.LineString(p)
    for k, p, i in ground
    if k == "bridge" and river.crosses(s.LineString(p))
}


def station(i):
    return river.project(bridges[i].intersection(river))


anchors = np.array(
    [
        [station(i), float(labels[name]["fig22_station_m"])]
        for i, name in matches.items()
    ]
)
assert len(bridges) == 5 and (np.diff(anchors, axis=0) > 0).all()


# Interpolate between matches, continue at unit scale to the ends of the figures.
def report_distance(m):
    a, b = anchors.T
    return np.interp(m, a, b) + np.minimum(m - a[0], 0) + np.maximum(m - a[-1], 0)


def profile(kind, m):
    x, y = profiles[kind]
    d = report_distance(m)
    # Approximate downstream fall outside each series. No bridge identity inferred.
    return np.interp(d, x, y) - 0.012 * (d - np.clip(d, x[0], x[-1]))


# Extend beyond the square to keep the channel open at both edges.
r = np.asarray(river.coords)
axis = s.LineString(np.vstack([2 * r[0] - r[1], r, 2 * r[-1] - r[-2]]))


def zone(radius):
    return axis.buffer(radius, join_style="mitre").intersection(extent)


bank, foot, water = map(zone, [17, 13, 7])
land = extent.difference(bank)
assert abs(land.area + bank.area - extent.area) < 1e-4
# Split at grid lines to limit long triangles and follow the longitudinal profile.
u, v = np.meshgrid(np.arange(-750, 750, 15), np.arange(-750, 750, 15))
cells = s.box(u.ravel(), v.ravel(), u.ravel() + 15, v.ravel() + 15)
tree = s.STRtree(cells)


def triangles(polys):
    polys = np.atleast_1d(polys)
    i, j = tree.query(polys, predicate="intersects")
    parts = s.intersection(polys[i], cells[j])
    tris = s.get_parts(s.constrained_delaunay_triangles(parts[s.area(parts) > 1e-8]))
    return s.get_coordinates(tris).reshape(-1, 4, 2)[:, :3, :]


# Interpret only outdoor stairs with a verified connection to an underground
# corridor. Map order runs toward the underground node below.
entrances = json.loads((here.parents[1]/"data/costanera/transit.json").read_text())
descents = {}
for point in entrances["points"]:
    if "stairs" not in point:
        continue
    way = point["stairs"]["way"]
    if way not in {985856806, 1569689111, 1569689113, 1167248715}:
        continue
    path = np.array(stairs[way].coords)
    if point["stairs"]["nodes"][0] == point["id"]:
        path = path[::-1]
    assert np.linalg.norm(path[-1]-[point["x"],point["z"]])<0.1
    descents[way] = (point,path)
assert len(descents)==4
holes = s.union_all([s.LineString(path).buffer(1.15,cap_style="flat",join_style="mitre")
                     for _,path in descents.values()])
# Keep street observations and inferred widths independent of the scene.
street_source=json.loads((here.parents[1]/"data/costanera/streets.json").read_bytes())
assert street_source["release"]==scene["release"] and street_source["source"]==entrances["source"]
facts={int(k):v for k,v in street_source["ways"].items()}
assert facts[195234374]["junction_nodes"]==facts[1557777157]["junction_nodes"]==[607196182]
channels={i:s.LineString(p) for k,p,i in ground if k=="canal" and tags[i].get("name")=="Canal San Carlos"}
# Open reaches only. The archived tunnel ways remain covered.
cuts={i:l.buffer(3.5,cap_style="flat",join_style="mitre").intersection(extent).difference(water)
      for i,l in channels.items()}
cut=s.union_all(list(cuts.values()))
assert cuts[195234374].boundary.intersection(water.boundary.buffer(1e-6)).length>6
plaza=land.difference(holes)
stairs_pad=s.union_all([s.LineString(p).buffer(1.85,join_style="mitre") for _,p in descents.values()])

def street_width(i,k):
    t=facts.get(i,{})
    try:
        width=float(t.get("width",0))
        if 2<=width<=35:return width
    except ValueError:pass
    n=t.get("lanes","")
    return 3.2*int(n) if n.isdigit() and 1<=int(n)<=8 else (12 if k=="major" else 7)

def surface_rules(flat=False):
    shapes={k:[] for k in ("park","road","major","walk","bridge","canal","zebra")}
    for k,p,i in ground:
        if k not in shapes or i in bridges or (i in viaducts and not flat) or i in channels:continue
        if k=="park":
            shapes[k].append(s.make_valid(s.Polygon(p)))
            continue
        line=s.LineString(p)
        if i==1192569135:
            # Tobalaba A. The mapped axis leaves too little clearance for
            # both a full lane and the stair. Taper an illustrative offset
            # back to the original endpoints, keeping the crossing connected.
            assert len(p)==2 and facts[i]["lanes"]=="1"
            a,b=p
            normal=(b-a)[::-1]*[-1,1]/line.length
            line=s.LineString([a,a+0.28*(b-a)+1.75*normal,a+0.52*(b-a)+1.75*normal,b])
        if k=="walk" and facts.get(i,{}).get("crossing") in ("marked","zebra"):
            for start in np.arange(0,line.length-0.2,0.85):
                a,b=[np.array(line.interpolate(t).coords[0]) for t in (start,min(start+0.42,line.length))]
                shapes["zebra"].append(s.LineString([a,b]).buffer(1.15,cap_style="flat"))
            # Keep the approach on each side. Asphalt clips only the middle.
        width={"walk":2.3,"bridge":11,"canal":7}.get(k) or street_width(i,k)
        shapes[k].append(line.buffer(width/2,cap_style="round" if k=="walk" else "flat",quad_segs=2,join_style="bevel"))
    # Resolve intersections once. Roads share an asphalt surface, with the
    # primary class owning overlaps. Preserve the landing around mapped stairs.
    base=extent if flat else plaza
    areas={k:s.union_all(v).intersection(base) for k,v in shapes.items()}
    areas["major"]=areas["major"].difference(stairs_pad)
    areas["road"]=areas["road"].difference(stairs_pad.union(areas["major"]))
    asphalt=areas["road"].union(areas["major"])
    areas["walk"]=areas["walk"].union(stairs_pad.intersection(base)).difference(asphalt)
    assert asphalt.intersection(stairs_pad).area<1e-6
    assert asphalt.intersection(areas["walk"]).area<1e-6
    areas["zebra"]=areas["zebra"].intersection(asphalt)
    for k in ("park","road","major"):
        areas[k]=areas[k].difference(cut)
    return areas

def geometry():
    yield "land", triangles(plaza.difference(cut))
    yield "wall", triangles(bank.difference(foot).difference(cut))
    yield "bed", triangles(foot.difference(cut))
    yield "water", triangles(water)
    for key,area in surface_rules().items():
        if not area.is_empty:yield key,triangles(area)

colors = {
    "land": "dfd7c5",
    "park": "92bc86",
    "road": "99a5ab",
    "major": "818f97",
    "walk": "faf2d8",
    "bridge": "697782",
    "canal": "469fad",
    "sanBed": "94775f",
    "sanCarlos": "268da0",
    "canalWall": "a48d76",
    "zebra": "fafafa",
    "wall": "a78663",
    "bed": "c4ad86",
    "water": "3195a7",
    "girder": "485667",
    "rail": "c2c8bb",
    "viaduct": "e7be83",
    "parapet": "916737",
    "metro": "e4c59b",
    "nosing": "735638",
    "lining": "59767a",
    "steps": "a46432",
    "flight": "d39b60",

    "stripe": "f3d794",
}
lifts = {
    "land": 0,
    "park": 0.09,
    "road": 0.2,
    "major": 0.23,
    "walk": 0.30,
    "bridge": 0.38,
    "canal": 0.34,
    "zebra": 0.32,
}


def terrain(model):
    with rasterio.open(source / "CC-BY" / (model + ".tif")) as ds:
        transform = pyproj.Transformer.from_crs(32719, ds.crs, always_xy=True)
        grid = ds.read(1, masked=True)
        assert not grid.mask.any()
        # Suppress residual roofs. This is a visual generalization, not a surveyed DTM.
        a = np.percentile(
            np.lib.stride_tricks.sliding_window_view(
                np.pad(grid, 2, mode="edge"), (5, 5)
            ),
            30,
            axis=(-2, -1),
        )
        a = np.lib.stride_tricks.sliding_window_view(
            np.pad(a, 1, mode="edge"), (3, 3)
        ).mean(axis=(-2, -1))
        affine = ~ds.transform

    def sample(xy):
        x, z = xy.T
        u, v = affine * transform.transform(350670 + x, 6301153 - z)
        u = np.clip(u - 0.5, 0, a.shape[1] - 1.001)
        v = np.clip(v - 0.5, 0, a.shape[0] - 1.001)
        i, j = u.astype(int), v.astype(int)

        def row(k):
            return a[k, i] * (1 - u + i) + a[k, i + 1] * (u - i)

        return row(j) * (1 - v + j) + row(j + 1) * (v - j)

    return sample


def river_values(xy):
    pts = s.points(xy)
    m = s.line_locate_point(river, pts)
    a = s.get_coordinates(s.line_interpolate_point(river, np.maximum(m - 0.25, 0)))
    b = s.get_coordinates(s.line_interpolate_point(river, m + 0.25))
    dx, dz = (b - a).T
    x, z = (xy - a).T
    crest = np.where(dx * z - dz * x < 0, profile("south", m), profile("north", m))
    return s.distance(axis, pts), crest, profile("bed", m)


def bridge_profile(i):
    line = bridges[i]
    p, q = map(np.array, line.coords)
    center = np.array(line.intersection(river).coords[0])
    if p[1] < q[1]:
        p, q = q, p
    if i in matches:
        row = labels[matches[i]]
        top, low = [
            [float(row[k + "_" + side + "_m"]) for side in ("south", "center", "north")]
            for k in ("grade", "girder")
        ]
    else:
        m = station(i)
        top = [max(profile("south", m), profile("north", m)) + 0.55] * 3
        low = np.array(top) - 2
    assert min(low) > profile("bed", station(i)) + 0.35
    return p,q,center,top,low


def bridge_faces(i):
    p,q,center,top,low = bridge_profile(i)
    line = bridges[i]
    side = np.array([q[1] - p[1], p[0] - q[0]]) * 5.5 / line.length

    def section(xy, h):
        return np.array([[x, h - zero, z] for x, z in (xy - side, xy + side)])

    def quad(a, b, c, d):
        return [[a, b, c], [a, c, d]]

    t = [section(x, h) for x, h in zip([p, center, q], top)]
    b = [section(x, h) for x, h in zip([p, center, q], low)]
    for j in range(2):
        yield "bridge", quad(*t[j], *t[j + 1][::-1])
        yield "girder", quad(*b[j], *b[j + 1][::-1])

        # Thin parapets and centre stripe are illustration, not survey data.
        def markings(pair):
            c = pair.mean(axis=0) + [0, 0.035, 0]
            d = (pair[1] - pair[0]) * 0.009
            return [c - d, c + d]

        yield "stripe", quad(*markings(t[j]), *markings(t[j + 1])[::-1])
        for k in range(2):
            start, end = t[j][k], t[j + 1][k]
            yield "rail", quad(start, end, end + [0, 0.80, 0], start + [0, 0.80, 0])
            yield "girder", quad(t[j][k], t[j + 1][k], b[j + 1][k], b[j][k])
    for j in (0, 2):
        yield "girder", quad(*t[j], *b[j][::-1])


def compile_mesh(model, groups):
    sample = terrain(model)
    approaches = []
    for i, line in bridges.items():
        m = station(i)
        for n, pt in enumerate(sorted(line.coords, key=lambda p: -p[1])):
            if i in matches:
                grade = float(
                    labels[matches[i]]["grade_" + ("south", "north")[n] + "_m"]
                )
            else:
                grade = max(profile("south", m), profile("north", m)) + 0.55
            approaches.append((pt, grade))

    def level(xy, kind):
        dist, crest, bed = river_values(xy)
        # Blend the banks and adjoining streets up to the deck ends.
        for pt, grade in approaches:
            weight = np.clip((24 - np.linalg.norm(xy - pt, axis=1)) / 16, 0, 1)
            crest = crest + (grade - 0.2 - crest) * weight
        if kind == "bed":
            return bed
        if kind == "water":
            return bed + 0.35
        if kind == "wall":
            return bed + (crest - bed) * np.clip((dist - 13) / 4, 0, 1)
        blend = np.clip((dist - 17) / 60, 0, 1)
        return crest + (sample(xy) - crest) * blend + lifts[kind]

    # Independent physics inputs. None of the color batches, layer masks or
    # display lifts participate in navigation.
    nav = dict(version=1,release=scene["release"],model=model,bank=list(bank.exterior.coords),
               canals=[p.tolist() for k,p,i in ground if k=="canal"],
               crossings=[p.tolist() for k,p,i in ground if k=="bridge" and i not in bridges],
               stairs=[list(line.coords) for line in stairs.values()], decks=[])
    nav["footbridges"]=[p.tolist() for k,p,i in ground if k=="walk" and
        tags[i].get("bridge")=="yes" and any(l.crosses(s.LineString(p)) for l in channels.values())]
    nav["widths"]={i:street_width(i,k) for k,p,i in ground if k in ("road","major")}
    for i in bridges:
        p,q,center,top,_ = bridge_profile(i)
        nav["decks"].append(dict(id=i, a=p.tolist(), b=q.tolist(), width=11,
            mid=float(np.linalg.norm(center-p)), y=[float(h-zero) for h in top]))
    stream = []
    ranges = []

    def emit(kind, xyz):
        xyz = np.asarray(xyz).reshape(-1, 9)
        ranges.append([kind, len(xyz)])
        rgb = (np.array(list(bytes.fromhex(colors[kind]))) / 255) ** 2.2
        stream.append(np.column_stack((xyz, np.tile(rgb, (len(xyz), 1)))))

    for k, tris in groups:
        xy, idx = np.unique(tris.reshape(-1, 2), axis=0, return_inverse=True)
        x, z = xy.T
        emit(k, np.stack([x, level(xy, k) - zero, z], axis=1)[idx.ravel()])
    for i in bridges:
        for k, tris in bridge_faces(i):
            emit(k, tris)
    # Vertical section per open canal reach. Limit the water to below the
    # lower bank and enforce downstream fall even across covered intervals.
    previous=np.inf
    outlet=195234374
    for way in (1291002771,30347117,211743420,1380891277,outlet):
        line=channels[way]
        section=cuts[way]
        d=np.linspace(0,line.length,int(line.length/3)+2)
        center=s.get_coordinates(s.line_interpolate_point(line,d))
        normal=np.gradient(center,axis=0)[:,::-1]*[-1,1]
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        low=np.minimum(level(center+3.5*normal,"land"),level(center-3.5*normal,"land"))
        top=np.minimum.accumulate(np.minimum(previous,low-1.2)+0.001*d)-0.001*d
        if way==outlet:
            # Descend toward the adjacent river profile. Follow the exact
            # river water elevation through the last few metres of the bed.
            top=np.linspace(min(previous,low[0]-1.2),level(center[-1:],"water")[0],len(d))
        previous=top[-1]
        def wet(xy):
            y=np.interp(s.line_locate_point(line,s.points(xy)),d,top)
            if way==outlet:
                w=np.clip((s.distance(axis,s.points(xy))-8)/7,0,1)
                y=y*w+level(xy,"water")*(1-w)
            return y
        def surface(xy,y):
            return np.column_stack((xy[:,0],y-zero,xy[:,1]))
        xy=triangles(section).reshape(-1,2)
        y=wet(xy)
        if way==outlet:
            mouth=s.distance(water.boundary,s.points(xy))<1e-6
            assert mouth.sum()>=2 and np.allclose(y[mouth],level(xy[mouth],"water"))
            assert np.ptp(y)>0.5
        emit("sanCarlos",surface(xy,y))
        emit("sanBed",surface(xy,y-0.35))
        # Split banks at the same 15 m grid and river boundaries as the ground.
        for kind,zone_area in (("land",land),("wall",bank.difference(foot)),("bed",foot)):
            rim=section.boundary.intersection(zone_area).difference(water.boundary.buffer(1e-6))
            pieces=s.get_parts(s.intersection(rim,cells[tree.query(rim)]))
            segments=[edge for p in pieces if p.geom_type=="LineString"
                      for edge in zip(list(p.coords),list(p.coords)[1:])]
            if not segments:continue
            xy=np.array(segments).reshape(-1,2)
            bottom=surface(xy,wet(xy)-0.35)
            upper=surface(xy,level(xy,kind))
            emit("canalWall",np.stack([upper[::2],upper[1::2],bottom[1::2],
                upper[::2],bottom[1::2],bottom[::2]],axis=1))
    # Illustrative tread markings indicate source steps, with no invented
    # vertical access through the adjacent buildings.
    def band(a,b,width):
        x,z=b-a
        r=np.array([-z,x])*width/(2*np.hypot(x,z))
        return np.array([a+r,a-r,b-r,b+r])
    def quad(kind,xy,y):
        xy=np.asarray(xy)
        xyz=np.column_stack((xy[:,0],np.broadcast_to(y,4),xy[:,1]))
        emit(kind,xyz[[0,1,2,0,2,3]])
    treads=[]
    for way,line in stairs.items():
        if way == 159710317 or way in descents:
            continue
        for d in np.arange(0.1,line.length-0.15,0.48):
            a,b=[np.array(line.interpolate(m).coords[0]) for m in [d,d+0.15]]
            xy=band(a,b,2.15)
            treads.extend(xy[[0,1,2,0,2,3]])
    xy=np.array(treads)
    emit("steps",np.column_stack((xy[:,0],level(xy,"land")-zero+0.39,xy[:,1])))
    # Trial clearance. Only the audited shared node has a vertical connection.
    for i,line in viaducts.items():
        a,b=np.array(line.coords)
        y=level(np.array([a,b]),"land")-zero+5
        nav["decks"].append(dict(id=i,a=a.tolist(),b=b.tolist(),width=2.3,
            mid=line.length/2,y=[y[0],float(y.mean()),y[1]],upper=True))
        xy=band(a,b,2.3)
        quad("viaduct",xy,y[[0,0,1,1]])
        for j,k in [(0,3),(1,2)]:
            quad("parapet",xy[[j,k,k,j]],y[[0,1,1,0]]+[-0.22,-0.22,1,1])
        if i == 159710318:
            # OSM 159710317 v6, incline=up, joins 159710318 v7 at node 1718226976.
            stair_base,head=np.array(stairs[159710317].coords)
            assert np.array_equal(head,b)
            base=float(level(stair_base[None,:],"land")[0]-zero)
            top=float(y[1])
            assert top>base
            nav["flight"]=dict(id=159710317,deck=i,a=stair_base.tolist(),b=b.tolist(),
                               width=2.3,y=[base,top],inferred=True)
            # Symbolic treads. Walking uses a separate continuous incline.
            n=30
            edges=np.linspace(stair_base,b,n+1)
            levels=np.linspace(base+0.32,top,n+1)
            for j,(u,v) in enumerate(zip(edges,edges[1:])):
                corners=band(u,v,2.3)
                if j==n-1:
                    corners[2:]=xy[[3,2]]
                quad("flight",corners,levels[j+1])
                quad("flight",corners[[0,1,1,0]],levels[[j,j,j+1,j+1]])
                for l,r in ((0,3),(1,2)):
                    quad("parapet",corners[[l,r,r,l]],
                         levels[[j,j+1,j+1,j]]+[-0.22,-0.22,1,1])
    nav["metro"]=[]
    for way,(point,path) in descents.items():
        vectors=np.diff(path,axis=0)
        lengths=np.linalg.norm(vectors,axis=1)
        distances=np.r_[0,np.cumsum(lengths)]
        normals=vectors[:,::-1]*[-1,1]/lengths[:,None]
        sides=[normals[0]]
        for u,v in zip(normals,normals[1:]):
            sides.append((u+v)/(1+np.dot(u,v)))
        sides=np.vstack([*sides,normals[-1]])*1.15
        left,right=path+sides,path-sides
        base=float(level(path[:1],"land")[0]-zero)
        depth=min(3.2,0.45*distances[-1])
        nav["metro"].append(dict(way=way,node=point["id"],path=path.tolist(),
            width=2.3,y=base,depth=depth,inferred=True,ref=point["tags"]["ref"]))
        # Decorative risers descend toward a closed end. The controller samples
        # the continuous grade, independent of the tread count and paint lift.
        quad("lining",[left[0],right[0],right[0],left[0]],
             [base-1,base-1,base+0.28,base+0.28])
        for j,length in enumerate(lengths):
            n=max(2,round(length/0.32))
            l=np.linspace(left[j],left[j+1],n+1)
            r=np.linspace(right[j],right[j+1],n+1)
            h=base+0.28-depth*np.linspace(distances[j],distances[j+1],n+1)/distances[-1]
            for m in range(n):
                if j or m:
                    quad("metro",[l[m],r[m],r[m],l[m]],h[[m,m,m+1,m+1]])
                a,b=0.85*l[m+1]+0.15*l[m],0.85*r[m+1]+0.15*r[m]
                quad("metro",[l[m],r[m],b,a],h[m+1])
                quad("nosing",[a,b,r[m+1],l[m+1]],h[m+1])
            for edge in (l,r):
                quad("lining",[edge[0],edge[-1],edge[-1],edge[0]],
                     [h[0]-0.5,h[-1]-0.5,base+1.15,base+1.15])
        quad("lining",[left[-1],right[-1],right[-1],left[-1]],
             [base-depth,base-depth,base+1.15,base+1.15])
    # Rendering texture sampled by the client, independent of building IDs.
    grid = np.linspace(-750, 750, 301)
    xy = np.stack(np.meshgrid(grid, grid), axis=-1).reshape(-1, 2)
    heights = (level(xy, "land") - zero).astype("<f4")
    assert np.isfinite(heights).all()
    result = np.concatenate(stream).astype("<f4")
    assert np.isfinite(result).all()
    out = here / "generated"
    out.mkdir(exist_ok=True)
    (out/(model+".nav.json")).write_text(json.dumps(nav,separators=(",",":")))
    heights.tofile(out / (model + ".heights"))
    result.tofile(out / (model + ".bin"))
    (out / (model + ".json")).write_text(
        json.dumps(
            {"release": scene["release"], "side": len(grid), "triangles": len(result), "ranges": ranges},
            separators=(",", ":"),
        )
    )
    print(model, len(result), "triangles", result.nbytes, "bytes", flush=True)


if __name__ == "__main__":
    groups = list(geometry())
    print("Crossing distances, local and report", anchors)
    for model in ["GEDTM30", "ANADEM"]:
        compile_mesh(model, groups)
    # Same planar decisions for the current flat view, with intact landings.
    flat={k:np.rint(100*s.get_coordinates(s.constrained_delaunay_triangles(area))
          .reshape(-1,4,2)[:,:3]).astype(int).tolist()
          for k,area in surface_rules(True).items() if k in ("road","major","walk","zebra")}
    (here/"generated/streets.json").write_text(json.dumps(flat,separators=(",",":")))
