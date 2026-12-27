"""Rebuild reviewed FAU hypotheses from the OpenAerialMap raster and Centro archive."""
import gzip, hashlib, json, sys
from pathlib import Path
import numpy as np
import rasterio
from scipy import ndimage as nd
import shapely as s

root=Path(__file__).resolve().parents[2]
path=Path(sys.argv[1])
digest=hashlib.sha256(path.read_bytes()).hexdigest()
if digest!='93949eb82cbda786cd8bee639e59eb94d065e827b39b4033d36701f8b2c14095':
    raise ValueError('Unexpected FAU GeoTIFF')
with rasterio.open(path) as ds:
    assert ds.crs.to_epsg()==32719
    transform=ds.transform
    rgb=ds.read().astype('i2')
    valid=ds.dataset_mask()>0
data=json.load(gzip.open(root/'data/centro/observations.json.gz'))
east,north=data['area']['origin']
def local(col,row):
    x,y=transform*(col,row)
    return [round(x-east,2),round(north-y,2)]
buildings=[]
paths=[]
for i,v,t,p,refs in data['ways']:
    if not s.LineString(p).intersects(s.box(-60,530,130,720)):continue
    if 'building' in t and refs[0]==refs[-1]:buildings.append(s.make_valid(s.Polygon(p)))
    if 'highway' in t:paths.append(s.LineString(p))
walls=s.union_all(buildings)
trees=[s.Point(p) for i,v,t,p in data['points'] if t.get('natural')=='tree']
avoid=s.union_all([walls.buffer(2),s.union_all(paths).buffer(2.6),s.MultiPoint(trees).buffer(4)])
# Approximate forecourt envelope manually interpreted in native pixels.
outline=[[1090,1740],[1430,1590],[1570,1360],[2530,760],[2840,860],
         [2700,1000],[2140,1500],[1360,2110],[1140,1970]]
court=s.Polygon([local(*p) for p in outline])
r,g,b=rgb
green=valid & (2*g-r-b>23) & (g>r) & (g>45)
neutral=valid & (rgb.max(0)-rgb.min(0)<28) & (g>100) & (g<234)
def fractions(mask):
    return mask[:2900,:3100].reshape(145,20,155,20).mean((1,3))
z,x=np.indices((145,155))
X=transform.c-east+(x*20+10)*transform.a
Z=north-transform.f-(z*20+10)*transform.e
inside=s.contains_xy(court,X,Z)
assert fractions(valid)[inside].min()>.95
paved=fractions(neutral)>.6
# Keep only broad vegetation clusters in the reviewed park strip.
density=nd.gaussian_filter(fractions(green),2)
peaks=np.argwhere((density==nd.maximum_filter(density,7)) & (density>.36))
crowns=[]
for j,i in sorted(peaks,key=lambda ji:-density[tuple(ji)]):
    a,c=local(int(i)*20+10,int(j)*20+10)
    if i<4 or i>150 or j<4 or j>140 or c>622-.51*a or avoid.intersects(s.Point(a,c)):continue
    if any(np.hypot(a-u,c-v)<6 for u,v,_ in crowns):continue
    crowns.append([a,c,round(2.4+2*density[j,i],1)])
record=dict(source='https://api.openaerialmap.org/meta/643e96a12155f00005463500',
            sha256=digest,date='2022-11-04',origin=[east,north],archive=data['source'],
            credit='Open Imagery Network contributors via OpenAerialMap, CC BY 4.0',
            method='FAU v1 · inferred pavement and canopy patches, not surveyed trees',
            forecourt=list(court.exterior.coords)[:-1],canopy=crowns,
            metrics=dict(valid_m2=round(valid.sum()*abs(transform.a*transform.e)),
                         envelope_m2=round(court.area),neutral_cells=int((inside&paved).sum()),
                         cells=int(inside.sum()),green_m2=round(green.sum()*abs(transform.a*transform.e))))
print(json.dumps(record,indent=2,ensure_ascii=False))
