"""Evaluate 2023 estimates without consulting reference heights for the screen."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
import shapely as s
import rasterio
root=Path(__file__).resolve().parents[2]
folder=Path(sys.argv[1])
model=root/'experiments/terrain/generated/centro'
scene=json.loads((model/'scene.json').read_text())
plan=json.loads((model/'shell.json').read_text())
overlap={i for a in plan['owners'] if len(a)>1 for i in a}
def estimate(p):
    inner=p.buffer(-2)
    if inner.area<64:return
    x,z,u,v=inner.bounds
    j,k=np.mgrid[int((z+1020)*2):int((v+1020)*2)+1,int((x+1760)*2):int((u+1760)*2)+1]
    keep=s.contains_xy(inner,k*.5-1759.75,j*.5-1019.75)
    j,k=j[keep],k[keep]
    if not len(j):return
    h=height[j,k]
    ok=(presence[j,k]>=.65)&(h>0)
    if ok.mean()<.6:return
    a,b,c=np.percentile(h[ok],[25,50,75])
    if not 3<=b<=90 or c-a>max(3,.35*b):return
    return float(b)
with rasterio.open(folder/'temporal.tif') as d:
    assert tuple(d.bounds)==(345960,6297400,349700,6300200) and d.res==(.5,.5)
    height,presence=d.read()
rows=[]
for i,name,mm,levels,ring,part,*extra in scene['buildings']:
    p=s.Polygon(np.array(ring)/10).buffer(0)
    est=estimate(p)
    if part or i in overlap or str(i) in plan['openings'] or extra:est=None
    rows.append((i,mm/1000 if mm else 0,levels*3.2 if levels else 0,est or 0))
def report(a,label,col=1):
    if len(a)==0:return
    y=a[:,col]
    pred=np.where(a[:,3]>0,a[:,3],7.)
    print(label,len(a),sum(a[:,3]>0),'MAE',*(round(abs(b-y).mean(),2) for b in [7,pred]),'median',*(round(np.median(abs(b-y)),2) for b in [7,pred]),'better/worse',sum(abs(pred-y)<abs(7-y)),sum(abs(pred-y)>abs(7-y)))
a=np.array(rows); direct=a[a[:,1]>0]
report(direct,'all tags')
for lo,hi in [(0,12),(12,30),(30,200)]:
    report(direct[(direct[:,1]>lo)&(direct[:,1]<=hi)],str(hi))
report(direct[direct[:,3]>0],'eligible')
report(a[(a[:,1]==0)&(a[:,2]>0)],'floor proxy',2)
trial={i:e for i,m,l,e in rows if not m and not l and e}
print('unknown',len(trial),np.percentile(list(trial.values()),[0,25,50,75,100]))
(folder/'trial.json').write_text(json.dumps(trial))
(folder/'bench.json').write_text(json.dumps(rows))
product={'source':'Google Open Buildings Temporal v1, 2023 (CC BY 4.0), adapted by OpenRM',
         'archive':scene['source'],'pixels':hashlib.sha256(np.stack([height,presence]).astype('<f4').tobytes()).hexdigest(),
         'metres':trial}
(folder/'temporal.json').write_text(json.dumps(product,indent=1,sort_keys=True)+'\n')
