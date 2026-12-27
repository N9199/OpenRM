"""Inspect new ground and eave coverage separately from the automatic proposals."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image,ImageDraw
from rasterio import Affine
from rasterio.features import rasterize
import shapely as s
from sites import points,HERE
from surfaces import score

folder=Path(sys.argv[1])
district=Path(sys.argv[2])
d=dict(np.load(folder/'fau-site.npz'))
transform=Affine(.25,0,float(d['left'])-347720,0,.25,6299180-float(d['top']))
def burn(faces):
    return rasterize([s.Polygon(f) for f in faces],transform=transform,out_shape=d['valid'].shape).astype(bool)
meta=json.loads((district/'GEDTM30.json').read_text())
plan=json.loads((district/'shell.json').read_text())
m=burn([np.array(tri)[:,[0,2]] for cap in plan['aerialRoofs'].values() for tri in cap['faces']])
roofs=m&~d['roof']
arr=np.fromfile(district/'GEDTM30.bin','<f4').reshape(-1,12)[:,:9].reshape(-1,3,3)[:,:,[0,2]]
pos=0
ground=[]
for k,n in meta['ranges']:
    if k=='forecourt':ground.append(burn(arr[pos:pos+n]))
    pos+=n
assert len(ground)==5
paved=np.logical_or.reduce(ground[1:4])
y,x=points(d['valid'],0).T
truth=np.array(list(''.join(json.loads((HERE/'surface-labels.json').read_text())['fau'])))
for key,mask,c in [('roof',roofs,'r'),('hard',paved,'p')]:
    print(key,[score(v,y,x,truth,c) for v in (d[key],d[key]|mask)])
# Blind crops from the newly covered area. Keep the sample indices independent of pixel values.
im=Image.fromarray(d['a'][:3].transpose(1,2,0))
sheet=Image.new('RGB',(780,780))
for i,a in enumerate([roofs,*ground[1:]]):
    yy=np.argwhere(a&d['valid'])
    print(i,len(yy)/16)
    for j,(y,x) in enumerate(yy[np.random.default_rng(2900+i).choice(len(yy),20,replace=False)]):
        tile=im.crop((x-10,y-10,x+11,y+11)).resize((76,76))
        ImageDraw.Draw(tile).ellipse((32,32,44,44),outline='#ff27cb')
        sheet.paste(tile,(78*(j%10),78*(2*i+j//10)))
sheet.save(folder/'surface-spots.png')
