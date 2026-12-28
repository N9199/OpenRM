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
    cut=s.Polygon()
    base=grade
    def slab(poly,lift,colour,kind='field'):
        q=surface(poly)
        emit(kind,vertices(q,base(q)+lift),colour)
    def solid(poly,lo,hi,colour,kind='field'):
        side_faces(poly,hi,lo,kind,colour)
        q=surface(poly)
        emit(kind,vertices(q,hi(q)),colour)
    def above(h):
        return lambda q:base(q)+h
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
        assert r['roof']=='continuous'
        axis=box(-5,55,-w,w)
        floor=poly.intersection(axis)
        roof=poly
        covered=floor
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
        # Soffit ribs are a schematic reading of the photographed steel
        # framework. Offsets follow the live ceiling when height edits change.
        ribs=plan["openings"][host]["ribs"]=[]
        for d in range(4,43,4):
            rib=box(d-.105,d+.105,-w+.01,w-.01)
            assert covered.covers(rib)
            def pt(xy,h):return [xy[0],h,xy[1]]
            for a,b in zip(rib.exterior.coords,list(rib.exterior.coords)[1:]):
                ribs.extend([[pt(a,0),pt(b,0),pt(b,-.32)],[pt(a,0),pt(b,-.32),pt(a,-.32)]])
            for tri in triangles(rib):ribs.append([pt(q,-.32) for q in tri])
        rings=[list(p.exterior.coords[:-1]) for p in pieces]
        slab(floor,.215,'c5bcb0')
        for d in (4,16,28,40):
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
            for j,(a,b) in enumerate(zip(route['path'],route['path'][1:])):
                v=np.subtract(b,a)
                def plane(q):
                    return route['y'][j]+(q-a)@v/(v@v)*(route['y'][j+1]-route['y'][j])
                for sign in (-1,1):
                    edge=s.LineString([a,b]).parallel_offset(route['width']/2+.08,'right' if sign<0 else 'left')
                    shape=edge.buffer(.078,cap_style='flat')
                    solid(shape,lambda q:plane(q)-.14,lambda q:plane(q)+.99,'c8b797','flight')
                    solid(edge.buffer(.042,cap_style='flat'),lambda q:plane(q)+.99,
                          lambda q:plane(q)+1.04,'705746','flight')
    if 'sport' in review:
        r=review['sport']
        v,t,p=ways[r['way']]
        assert v==r['version'] and 'basketball' in t['sport']
        pitch=s.Polygon(p)
        # Excavate the terrain, then span the changing rim height with
        # red seating tiers and finer treads in the four access gaps.
        run=r['bankRun']
        cut=pitch.buffer(run,join_style='mitre')
        bottom=float(grade(surface(cut)).min())-r['minDrop']
        base=flat(bottom)
        slab(pitch,.17,'c4b7aa')
        x,z=pitch.centroid.coords[0]
        point=lambda a,b:s.Point(x+a,z+b)
        def line(a,b,width=.075):
            return s.LineString([point(*a),point(*b)]).buffer(width,cap_style='flat')
        slab(point(0,0).buffer(2).boundary.buffer(.07).union(line((0,-12),(0,12))),.24,'fff2d4')
        nav['court']=dict(ring=p,run=run,bottom=bottom,outer=list(cut.exterior.coords))
        gaps=line((0,-25),(0,25),3).union(line((-25,0),(25,0),2))
        n=r['bankTiers']
        # Intersect each annulus with the terrain triangles. The top
        # edge joins the same interpolated grade used for the park mesh.
        def level(xy,t):
            return bottom+.17+(grade(xy)-bottom-.17)*t
        for access,steps in [(False,n),(True,n*3)]:
            for j in range(steps):
                lo,hi=j/steps,(j+1)/steps
                inner=pitch.buffer(run*lo,join_style='mitre')
                outer=pitch.buffer(run*hi,join_style='mitre')
                band=outer.difference(inner)
                portion=lambda a:a.intersection(gaps) if access else a.difference(gaps)
                q=surface(portion(band))
                emit('field',vertices(q,level(q,hi)),'d5b89a' if access else 'bf765c')
                for linepart in s.get_parts(portion(inner.boundary)):
                    if linepart.geom_type!='LineString':continue
                    q=np.array(s.segmentize(linepart,.35).coords)
                    low=vertices(q,level(q,lo))
                    high=vertices(q,level(q,hi))
                    emit('field',np.stack([low[:-1],low[1:],high[1:],low[:-1],high[1:],high[:-1]],axis=1),'98523d')
        # Seat ends face the narrower walking steps.
        for bank in s.get_parts(cut.difference(pitch).difference(gaps)):
            for a,b in zip(bank.exterior.coords,list(bank.exterior.coords)[1:]):
                if gaps.boundary.distance(s.Point(np.mean([a,b],axis=0)))>.001:continue
                side=s.LineString([a,b])
                for j in range(n):
                    piece=side.intersection(pitch.buffer(run*(j+1)/n,join_style='mitre')).difference(pitch.buffer(run*j/n,join_style='mitre'))
                    if piece.length<.001:continue
                    q=np.array(s.segmentize(piece,.15).coords)
                    low=vertices(q,level(q,j/n))
                    high=vertices(q,level(q,(j+1)/n))
                    emit('field',np.stack([low[:-1],low[1:],high[1:],low[:-1],high[1:],high[:-1]],axis=1),'98523d')
        walls=cut.buffer(-.18).boundary.buffer(.14)
        walls=walls.difference(line((0,-22),(0,22),3)).difference(line((-22,0),(22,0),2))
        nav['courtWalls']=[]
        for piece in s.get_parts(walls):
            assert not piece.interiors
            nav['courtWalls'].append(list(piece.exterior.coords[:-1]))
            solid(piece,lambda q:grade(q)-.22,lambda q:grade(q)+r['trialWall'],'a95345')
        for sign in (-1,1):
            a=sign*13
            slab(line((a,-5),(a,5)),.24,'eee5cd')
            for b in (-5,5):
                slab(line((a,b),(a-sign*5,b)),.24,'eee5cd')
            slab(line((a-sign*5,-5),(a-sign*5,5)),.24,'eee5cd')
            for b in (-1.6,1.6):
                solid(point(a,b).buffer(.07,quad_segs=3),base,above(2.48),'f3eee1')
            solid(line((a,-1.66),(a,1.66)),above(2.4),above(2.55),'faf4e4')
            solid(line((a,-.9),(a,.9)),above(3.1),above(4.18),'e5e8df')
            solid(point(a,0).buffer(.08),above(2.5),above(3.2),'434e4f')
            ring=point(a-sign*.36,0).buffer(.25)
            side_faces(ring,above(3.29),above(3.21),'field','b14026')
    return cut
