"""Prepare private views and independent, uniform visual checks for the roof and ground trial."""
from pathlib import Path
import sys,json
import rasterio as rio
from rasterio.features import rasterize
import numpy as np
import shapely as s
from survey import load,project,controls,HERE
from PIL import Image,ImageDraw

def points(valid,index):
    ids=np.argwhere(valid)
    return ids[np.random.default_rng(28122026+index).choice(len(ids),80,replace=False)]


def prepare(folder,name,index,ref):
    with load(folder,name) as ds:
        l,b,r,t=ds.bounds
        h,w=round((t-b)*4),round((r-l)*4)
        transform=rio.Affine(.25,0,l,0,-.25,t)
        a=project(ds,transform,(h,w))
    valid=a[3]>248
    types={'roof':[],'hard':[]}
    clip=s.box(l,b,r,t)
    def add(poly,kind):
        if poly.intersects(clip):types[kind].append(poly)
    for oid,k,p in ref['features']:
        if not l-250<p[0][0]<r+250 or not b-250<p[0][1]<t+250:continue
        if k=='roof' and len(p)>3 and p[0]==p[-1]:add(s.make_valid(s.Polygon(p)),'roof')
        if k in ('footway','steps','path','pedestrian','cycleway','residential','primary','secondary','tertiary','service','unclassified'):
            add(s.LineString(p).buffer(1.15 if k in ('footway','steps','path','pedestrian','cycleway') else 3.5),'hard')
    def burn(items):
        return rasterize(items,out_shape=(h,w),transform=transform).astype(bool)
    roof,hard=[burn(types[k]) for k in ('roof','hard')]
    if name=='fau':
        # Score the deployed mesh including prior aerial paving, not raw OSM.
        district=Path(sys.argv[2])
        sc=json.loads((district/'scene.json').read_text())
        x,y=sc['origin']
        def geo(p):return s.Polygon([(x+dx,y-dz) for dx,dz in p])
        roof=burn([geo(np.array(row[4])/10) for row in sc['buildings']])
        faces=np.fromfile(district/'GEDTM30.bin','<f4').reshape(-1,12)[:,:9].reshape(-1,3,3)[:,:,[0,2]]
        offset=0
        items=[]
        for k,n in json.loads((district/'GEDTM30.json').read_text())['ranges']:
            if k in ('walk','cycle','road','major','steps','forecourt','zebra','bridge'):
                f=faces[offset:offset+n]
                items.extend(geo(tri) for tri in f[(f[:,:,0].min(1)<115)&(f[:,:,0].max(1)>-50)&(f[:,:,1].min(1)<700)&(f[:,:,1].max(1)>545)])
            offset+=n
        hard=burn(items)
    np.savez_compressed(folder/(name+'-site.npz'),a=a,valid=valid,roof=roof,hard=hard&~roof,left=l,top=t)
    canvas=Image.new('RGB',(800,640))
    image=Image.fromarray(a[:3].transpose(1,2,0))
    for n,(j,i) in enumerate(points(valid,index)):
        tile=image.crop((i-16,j-16,i+17,j+17)).resize((78,78))
        ImageDraw.Draw(tile).ellipse((34,34,44,44),outline='#ff27cb')
        canvas.paste(tile,(80*(n%10),80*(n//10)))
    canvas.save(folder/(name+'-checks.png'))


if __name__=='__main__':
    folder=Path(sys.argv[1])
    ref=json.loads((folder/'ref.json').read_text())
    assert ref['source']==json.loads((HERE/'../../data/centro/fau.json').read_text())['archive']
    for i,k in enumerate(controls):prepare(folder,k,i,ref)
