"""Ground obstacles and unverified deck supports have separate outputs."""
import json
import numpy as np
import shapely as s


def build(folder,data,plan,nav,areas,holes,grade,surface,vertices,emit):
    src=json.loads((folder/'walls.json').read_text())
    assert src['source']==data['source']
    gates=[s.Point(p).buffer(1.45) for i,v,t,p in data['points'] if t.get('barrier')=='gate']
    protected=s.union_all([areas[k] for k in ('walk','road','major','cycle','steps','bridge')]+[holes,*gates])
    # Keep conflicts as clipped intervals. Never seal off mapped gates or approaches.
    # Wall 1180651124 is parallel to the bridge. Excluding only the
    # ground paths left a short wall isolated at the street-side abutment.
    abutment=s.LineString(next(r['path'] for r in nav['routes'] if r['way']==1359370519))
    protected=protected.buffer(.48).union(abutment.buffer(2.25))
    walls=[]
    audit=plan['wallReview']={}
    for i,v,t,p in src['ways']:
        assert t['barrier']=='wall'
        raw=s.LineString(p)
        kept=raw.difference(protected)
        audit[i]=dict(version=v,length=raw.length,retained=kept.length)
        walls.append(kept.buffer(.10,join_style='mitre',cap_style='flat'))
    mask=s.union_all(walls)
    rings=nav['wallSolids']=[]
    # Using convex pieces here keeps the interior of a wall loop open.
    for poly in s.get_parts(mask):
        if poly.area<.001:continue
        xy=surface(poly)
        top=grade(xy)+1.75
        emit('partition',vertices(xy,top),'d6c6ad')
        for tri in s.get_parts(s.constrained_delaunay_triangles(poly)):
            rings.append(list(tri.exterior.coords[:-1]))
        for ring in [poly.exterior,*poly.interiors]:
            q=np.array(s.segmentize(ring,1).coords)
            y=grade(q)
            a,b=vertices(q,y-.08),vertices(q,y+1.75)
            emit('partition',np.stack([a[:-1],a[1:],b[1:],a[:-1],b[1:],b[:-1]],axis=1),'bda988')
    print('wall length',sum(r['length'] for r in audit.values()),sum(r['retained'] for r in audit.values()),len(rings))

    # A display hypothesis, never a collision object. Keep bearings inside
    # their deck and away from streets, lower paths, walls and stair mouths.
    paths={i:p for i,v,t,p,n in data['ways']}
    blocked=s.union_all([protected,mask]+[s.LineString(r['path']).buffer(r['width']/2)
                          for r in nav['routes'] if r['mode']=='flight'])
    blocked=blocked.buffer(.45)
    s.prepare(blocked)
    pillars=plan['trialColumns']=[]
    for i,rec in plan['sections'].items():
        deck=rec['deck']
        if not deck or 'plane' not in deck:continue
        path=s.LineString(paths[i])
        span=path.buffer(deck['width']/2,cap_style='flat')
        a,b,c=deck['plane']
        for d in np.arange(3.,path.length-1.,8.):
            centre=path.interpolate(d)
            if blocked.intersects(centre) or any(centre.distance(s.Point(r['xy']))<4 for r in pillars):continue
            x,z=centre.coords[0]
            shape=centre.buffer(.24,quad_segs=4)
            if not span.covers(shape):continue
            q=np.asarray(shape.exterior.coords)
            y=q[:,0]*a+q[:,1]*b+c-.15
            low,high=vertices(q,grade(q)-.05),vertices(q,y)
            emit('supports',np.stack([low[:-1],low[1:],high[1:],low[:-1],high[1:],high[:-1]],axis=1),'b6b2a5')
            pillars.append(dict(parent=i,xy=[x,z],radius=.24))
    print('trial columns',len(pillars))
