"""Export street-adjacent polygons separately and check roof edge contrast."""
from pathlib import Path
import json,sys
import numpy as np
import shapely as s
import rasterio as rio
from rasterio.features import rasterize,shapes
folder=Path(sys.argv[1])
ref=json.loads((folder/'ref.json').read_text())
results={}
for key in ('fau','uav0','uav2','uav3'):
    d=np.load(folder/(key+'-site.npz'))
    u=json.loads((folder/(key+'-urban.json')).read_text())
    x,y=u['origin']
    gray=d['a'][:3].mean(0)
    h,w=gray.shape
    clip=s.box(x,y-h/4,x+w/4,y)
    roads=[]
    for _,k,p in ref['features']:
        if k in ('primary','secondary','tertiary','residential','unclassified','service'):
            road=s.LineString(p)
            if road.distance(clip)<8:roads.append(road)
    network=s.union_all(roads)
    band=network.buffer(6.5).difference(network.buffer(3.5))
    transform=rio.Affine(.25,0,x,0,-.25,y)
    m=rasterize([band],out_shape=gray.shape,transform=transform).astype(bool)
    m&=np.load(folder/(key+'-fringe.npy'))
    parts=[]
    for geom,_ in shapes(m.astype('uint8'),mask=m,transform=transform):
        g=s.geometry.shape(geom).buffer(0)
        if g.area>=4 and g.length**2>25*g.area:parts.append(g.simplify(.2))
    (folder/(key+'-sidewalks.wkt')).write_text(s.union_all(parts).wkt)
    wins=[]
    for l in u['lines']:
        a,b=np.array(l)[[0,-1]]
        size=np.linalg.norm(b-a)
        if size<3:continue
        n=(b-a)[::-1]*[1,-1]/size
        q=np.linspace(a,b,round(size*4))
        j,i=((q[None,:,:]+np.array([-.25,.25,-1.25,-.75,.75,1.25])[:,None,None]*n)*4).astype(int).transpose(2,0,1)
        if j.min()<0 or i.min()<0 or j.max()>=w or i.max()>=h:continue
        if not d['valid'][i,j].all():continue
        c=np.abs(np.diff(gray[i,j].reshape(3,2,-1),axis=1)).mean((1,2))
        wins.append(c[0]>max(c[1:]))
    results[key]=dict(u['result'],wins=int(sum(wins)),tested=len(wins),sidewalks=len(parts),sidewalk_area=round(sum(p.area for p in parts),1))
print(json.dumps(results,indent=2))
