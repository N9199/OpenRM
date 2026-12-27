"""Reviewed Centro interpretations. Coordinates in local metres except scene rings."""
import numpy as np
import shapely as s
from roof_forms import triangles
from structures import CANOPIES, SPANS, form
from levels import BORJA, PUC

# Only through routes with both ends shared with the building and continuing streets.
# way -> (version, host, inferred horizontal width, inferred headroom)
PASSAGES={1019599748:(3,807000690,5.6,4.2),1168315484:(2,1168315485,3,3.6)}
UC={1455212970,1455212971,1455212972,1455212973,1455212974,1455212975,1455212979,1455212980}
DECKS=BORJA|PUC|{1180651107,1180651092,1359370519,1190175785}
UNDER={162513730,1180651139,23321627,1181253233}


def interpret(data,scene):
    ways={i:(v,t,p,n) for i,v,t,p,n in data['ways']}
    records={}
    for row in scene['buildings']:
        i=row[0]
        poly=s.Polygon(np.asarray(row[4])/10).buffer(0)
        if not s.box(-390,315,240,995).contains(poly.centroid) and i not in {r[1] for r in PASSAGES.values()}:continue
        v,t,_,_=ways[i]
        roof=dict(extent='footprint',shape='unknown')
        if i in UC:
            roof.update(shape=t['roof:shape'],rise=float(t['roof:height']))
            assert 0<roof['rise']<float(t['height']) and roof['shape'] in ('hipped','pyramidal')
        records[i]=dict(version=v,roof=roof,enclosure='assumed',deck=None,below=None)
    for i in sorted(set(CANOPIES)|set(SPANS)|DECKS|UNDER|set(PASSAGES)):
        v,t,p,n=ways[i]
        r=records[i]=dict(version=v,roof=None,enclosure=None,deck=None,below=None)
        if i in CANOPIES:
            r['roof']=dict(extent='outline',shape='unknown')
            r['below']=dict(mode='unblocked',access='unknown')
        if i in SPANS or i in DECKS:
            r['deck']=dict(layer=t.get('layer'),route=i not in SPANS and i not in PUC)
            r['below']=dict(mode='retain-ground',access='unknown')
        if i in SPANS or i in CANOPIES:
            shape,rise=form(i,v,t,p)
            r['slab']=dict(ring=list(shape.exterior.coords),trialRise=rise)
        if i in UNDER:
            r['below']=dict(mode='tunnel',signedLimit=t.get('maxheight'))
        if i in PASSAGES:
            version,host,width,clearance=PASSAGES[i]
            assert v==version and t.get('tunnel')=='building_passage' and len(p)==2
            assert not {'access','foot','layer'}.intersection(t)
            for node in n:
                assert node in ways[host][3]
                assert any(k!=i and node in ns and tags.get('highway') for k,(_,tags,_,ns) in ways.items())
            records[host]['enclosure']='partial'
            records[host]['opening']=i
            r['below']=dict(mode='through',host=host,path=p,width=width,clearance=clearance,access='unverified')
    return records


def pitched(poly,shape,rise,domain):
    # Clip a hip or pyramid to the actual part, keeping eaves at the wall.
    rect=np.asarray(poly.minimum_rotated_rectangle.exterior.coords[:4])
    a,b=rect[1]-rect[0],rect[3]-rect[0]
    if np.linalg.norm(a)<np.linalg.norm(b):a,b=b,a
    mid=rect.mean(axis=0)
    d=(a/np.linalg.norm(a))*max(0,(np.linalg.norm(a)-np.linalg.norm(b))/2)
    if shape=='pyramidal':d*=0
    ridge=s.LineString([mid-d,mid+d]) if np.linalg.norm(d)>0 else s.Point(mid)
    assert poly.contains(ridge)
    # Split the footprint using ridge endpoints, then clip to each owned cell.
    points=np.asarray(poly.exterior.coords[:-1])
    mesh=[]
    for a,b in zip(points,np.roll(points,-1,axis=0)):
        f,g=[mid+d*(1 if (q-mid)@d>0 else -1) for q in (a,b)]
        for face,peak in [([a,b,f],False),([b,g,f],True)]:
            plane=s.Polygon(face)
            if plane.area<1e-7:continue
            coeff=np.linalg.solve(np.column_stack([face,np.ones(3)]),[0,rise if peak else 0,rise])
            for tri in triangles(domain.intersection(plane)):
                mesh.append([[x,float(np.clip(np.dot([x,z,1],coeff),0,rise)),z] for x,z in tri])
    area=sum(s.Polygon([(x,z) for x,y,z in tri]).area for tri in mesh)
    assert abs(area-domain.area)<.001,(area,domain.area)
    return mesh


def compile_sections(records,scene,plan,nav,grade,surface):
    rows={r[0]:s.Polygon(np.asarray(r[4])/10) for r in scene['buildings'] if r[0] in records}
    plan['sections']=records
    plan['profiles']={}
    plan['openings']={}
    nav['groundSolids']={}
    for j,owners in enumerate(plan['owners']):
        for i in set(owners)&UC:
            roof=records[i]['roof']
            domain=s.union_all([s.Polygon(np.array(t)/10) for t in plan['roofs'][j]])
            plan['profiles'].setdefault(j,{})[i]=pitched(rows[i],roof['shape'],roof['rise'],domain)
    for i in PASSAGES:
        desc=records[i]['below']
        host=desc['host']
        poly=rows[host]
        corridor=s.LineString(desc['path']).buffer(desc['width']/2,cap_style='square')
        opening=poly.intersection(corridor)
        remaining=poly.difference(corridor)
        pieces=list(s.get_parts(remaining))
        assert len(pieces)==2 and all(not g.interiors for g in pieces)
        assert [a for a in plan['owners'] if host in a]==[[host]]
        rings=[list(g.exterior.coords[:-1]) for g in pieces]
        nav['groundSolids'][host]=dict(source=i,rings=rings)
        ceiling=float(grade(surface(opening)).max())+desc['clearance']
        plan['openings'][host]=dict(rings=rings,ceiling=ceiling,
            soffit=[tri.tolist() for tri in triangles(opening)])


def hypothesis(candidate):
    """An unverified roof observation may coexist with a mapped route."""
    return dict(source='Google Open Buildings v3',id=candidate['id'],
                roof=dict(extent='proposal',ring=candidate['ring'],score=candidate['score']),
                enclosure=None,deck=None,below=None,review=candidate['kind'],
                conflicts=candidate['crossings'],agreement=candidate['agreement'])
