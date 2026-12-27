"""Recover reviewed candidates by index. Manual traces use the 6 pixels/m inspection overlay."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
import shapely as s
from rasterio.features import rasterize
from rasterio import Affine

root=Path(__file__).resolve().parents[2]
folder=Path(sys.argv[1])
fau=json.loads((root/'data/centro/fau.json').read_text())
source=json.loads((folder/'fau-regions.json').read_text())
data=np.load(folder/'fau-site.npz')
rgb=data['a'][:3]
t=Affine(.25,0,float(data['left'])-347720,0,.25,6299180-float(data['top']))
scene=json.loads((Path(sys.argv[2])/'scene.json').read_text())
def trace(points):
    return [[round(x/6-44.13,2),round(z/6+548.96,2)] for x,z in points]
def ring(poly):
    return np.array(poly.exterior.coords[:-1]).round(2).tolist()
# Roof labels describe the visible finish, not construction materials.
selection={154636745:('light',0),154636750:('rose',2),154636743:('rose',None),
           154636756:('rust',None),154636753:('light',5),154636742:('light',None),
           154636752:('rust',1)}
roofs=[]
for i,n,h,l,p,_ in scene['buildings']:
    if i not in selection:continue
    tone,region=selection[i]
    geom=s.Polygon(np.array(p)/10)
    inside=rasterize([geom.buffer(-.8)],out_shape=data['valid'].shape,transform=t).astype(bool)
    valid=inside&data['valid']
    if not valid.any():raise ValueError(n)
    sample=rgb[:,valid]
    roofs.append(dict(way=i,ring_hash=hashlib.sha256(json.dumps(p).encode()).hexdigest(),
                      visible=round(float(valid.sum()/inside.sum()),3),
                      median=np.median(sample,axis=1).round().astype(int).tolist(),
                      finish=tone,extension=region,edge=ring(s.geometry.shape(source['extension'][region])) if region!=None else []))
# Trace the visible portions between candidate fragments. Do not bridge the tree-covered gaps.
paths=[
 ('paving',[1],[(150,536),(193,515),(230,514),(253,508),(274,535),(254,553),(221,535),(179,567)]),
 ('paving',[0],[(804,313),(844,270),(873,264),(893,294),(866,330),(840,343)]),
 ('walk',[3,26,29,31],[(558,142),(586,125),(627,96),(652,81),(669,46),(684,31),(717,32),(720,42),(690,48),(675,65),(665,93),(634,111),(593,139),(566,155)]),
 ('walk',[12,14,16,17],[(432,124),(461,145),(507,168),(535,152),(551,159),(512,185),(452,157),(422,132)]),
 ('walk',[2,4,6,11],[(70,378),(226,274),(239,298),(86,404)]),
 ('walk',[7,10],[(605,258),(657,226),(707,193),(715,206),(660,241),(615,266)]),
 ('yard',[2],[(92,605),(121,589),(145,608),(182,649),(161,667),(132,643)]),
 ('yard',[3],[(649,472),(674,461),(714,499),(741,531),(719,541),(697,527)]),
 ('yard',[5],[(555,533),(590,514),(626,559),(608,580)]),
 ('plant',[],[(292,618),(310,604),(368,687),(354,696)]),
 ('plant',[],[(404,713),(477,695),(513,742),(445,788)]),
 ('plant',[],[(520,619),(552,651),(568,685),(545,682),(493,608)]),
 ('plant',[],[(206,691),(273,762),(246,808),(164,755)]),
 ('plant',[],[(90,452),(166,416),(202,406),(262,413),(231,451),(159,480),(118,488)])]
out=dict(sha256=fau['sha256'],archive=fau['archive'],origin=fau['origin'],date=fau['date'],credit=fau['credit'],
    roofs=roofs,ground=[dict(kind=k,candidates=c,trace=trace(pts)) for k,c,pts in paths])
print(json.dumps(out,ensure_ascii=False,separators=(',',':')))
