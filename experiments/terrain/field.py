"""Build trial surfaces from reviewed object types and existing mapped anchors."""
import json
import numpy as np
import shapely as s
from roof_forms import triangles


def build(folder,data,scene,plan,nav,grade,surface,vertices,emit,side_faces,flat):
    doc=json.loads((folder/'field.json').read_text())
    obs=doc['observations']
    review=doc['interpretations']
    ways={i:(v,t,p) for i,v,t,p,n in data['ways']}
    assert set(review)<=set(obs)
    def slab(poly,lift,colour,kind='field'):
        q=surface(poly)
        emit(kind,vertices(q,grade(q)+lift),colour)
    def solid(poly,lo,hi,colour,kind='field'):
        side_faces(poly,hi,lo,kind,colour)
        q=surface(poly)
        emit(kind,vertices(q,hi(q)),colour)
    def above(h):
        return lambda q:grade(q)+h
    if 'hall' in review:
        r=review['hall']
        host,way=r['host'],r['way']
        version,t,path=ways[way]
        assert version==r['version'] and t.get('highway')=='footway' and t['layer']=='-1'
        assert [a for a in plan['owners'] if host in a]==[[host]]
        assert host not in plan['openings']
        poly=s.Polygon(next(np.array(a[4])/10 for a in scene['buildings'] if a[0]==host))
        start,end=np.array(path[::-1])
        along=(end-start)/np.linalg.norm(end-start)
        across=along[::-1]*[-1,1]
        pos=lambda d,w:start+along*d+across*w
        def box(a,b,l,h):
            return s.Polygon([pos(a,l),pos(a,h),pos(b,h),pos(b,l)])
        w=r['trialWidth']/2
        split=r['trialCover']
        axis=box(-5,55,-w,w)
        court=box(split,55,-w,w)
        floor=poly.intersection(axis)
        roof=poly.difference(court)
        covered=poly.intersection(box(-5,split,-w,w))
        pieces=list(s.get_parts(poly.difference(axis)))
        assert len(pieces)==2 and all(not p.interiors for p in pieces)
        assert abs(covered.area+sum(p.area for p in pieces)-roof.area)<.001
        ceiling=float(grade(surface(covered)).max())+r['trialClearance']
        def edges(parts):
            return [[a,b,poly.boundary.distance(s.Point(np.mean([a,b],axis=0)))>.002]
                    for p in parts for a,b in zip(p.exterior.coords,p.exterior.coords[1:])]
        plan['sections'][host].update(enclosure='partial',opening=way)
        plan['sections'][way]=dict(version=version,below=dict(host=host,path=path,mode='field',
            width=2*w,clearance=r['trialClearance'],access='unverified'))
        plan['openings'][host]=dict(ceiling=ceiling,segments=edges(pieces),
            upper=edges([roof]),cap=[a.tolist() for a in triangles(roof)],
            soffit=[a.tolist() for a in triangles(covered)])
        posts=plan["openings"][host]["posts"]=[]
        rings=[list(p.exterior.coords[:-1]) for p in pieces]
        slab(floor,.215,'c5bcb0')
        for d in (4,13):
            for side in (-1,1):
                post=box(d-.32,d+.32,side*(w-1.45)-.32,side*(w-1.45)+.32)
                assert covered.contains(post)
                rings.append(list(post.exterior.coords[:-1]))
                posts.extend(edges([post]))
        nav['groundSolids'][host]=dict(source=way,rings=rings)
        for d in (6,15):
            for k in range(-6,7):
                slab(box(d,d+1.1,k*.64-.14,k*.64+.14),.232,'edbb46')
        for side in (-1,1):
            slab(box(1,42,side*2-.12,side*2+.12),.23,'aaa39b')
    if 'stairs' in review:
        for route in nav['routes']:
            if route['way'] not in review['stairs']['candidates']:continue
            a,b=np.array(route['path'])
            v=b-a
            def plane(q):
                return route['y'][0]+(q-a)@v/(v@v)*np.diff(route['y'])[0]
            for sign in (-1,1):
                edge=s.LineString([a,b]).parallel_offset(route['width']/2+.08,'right' if sign<0 else 'left')
                solid(edge.buffer(.078,cap_style='flat'),lambda q:plane(q)-.14,
                      lambda q:plane(q)+.99,'c8b797','flight')
    if 'sport' in review:
        r=review['sport']
        v,t,p=ways[r['way']]
        assert v==r['version'] and 'basketball' in t['sport']
        pitch=s.Polygon(p)
        slab(pitch,.225,'c4b7aa')
        x,z=pitch.centroid.coords[0]
        point=lambda a,b:s.Point(x+a,z+b)
        def line(a,b,width=.075):
            return s.LineString([point(*a),point(*b)]).buffer(width,cap_style='flat')
        slab(point(0,0).buffer(2).boundary.buffer(.07).union(line((0,-12),(0,12))),.24,'fff2d4')
        walls=pitch.buffer(-.24).boundary.buffer(.14)
        walls=walls.difference(line((0,-22),(0,22),3)).difference(line((-22,0),(22,0),2))
        nav['courtWalls']=[]
        for piece in s.get_parts(walls):
            assert not piece.interiors
            nav['courtWalls'].append(list(piece.exterior.coords[:-1]))
            solid(piece,grade,above(.23+r['trialWall']),'a95345')
        for sign in (-1,1):
            a=sign*13
            slab(line((a,-5),(a,5)),.24,'eee5cd')
            for b in (-5,5):
                slab(line((a,b),(a-sign*5,b)),.24,'eee5cd')
            slab(line((a-sign*5,-5),(a-sign*5,5)),.24,'eee5cd')
            for b in (-1.6,1.6):
                solid(point(a,b).buffer(.07,quad_segs=3),grade,above(2.48),'f3eee1')
            solid(line((a,-1.66),(a,1.66)),above(2.4),above(2.55),'faf4e4')
            solid(line((a,-.9),(a,.9)),above(3.1),above(4.18),'e5e8df')
            solid(point(a,0).buffer(.08),above(2.5),above(3.2),'434e4f')
            ring=point(a-sign*.36,0).buffer(.25)
            side_faces(ring,above(3.29),above(3.21),'field','b14026')
