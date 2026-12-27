"""Score only the reviewed subset and cross-check independent Sentinel windows."""
import sys
from pathlib import Path
import json
import numpy as np
from survey import HERE,ROOT,packet,precision,controls,load
sys.path.insert(0,str(ROOT/'experiments/terrain'))
from aerial import reviewed

folder=Path(sys.argv[1])
d=ROOT/'data/centro'
base=json.loads((d/'fau.json').read_text())
active=reviewed(d,base)
with load(folder,'fau') as ds:
    left,_,_,top=ds.bounds
    e,n=base['origin']
with np.load(folder/'fau-local.npz') as a:
    valid,green,old=(a[k] for k in ['valid','green','old'])
circles=[(round((x+e-left)*4-.5),round((z-n+top)*4-.5),round(4*r)) for x,z,r in active['patches']]
blob,patches=packet(circles,valid.shape,1)
w,h,yes,no=controls['fau']
for key,view in [('baseline',old),('reviewed',old|patches)]:
    print(key,precision(view,green,valid),[sum(int(view[round(y*len(view)/h),round(x*view.shape[1]/w)]) for x,y in p) for p in [yes,no]])
print('payload',len(blob),'incremental area m²',int((patches&~old&valid).sum())/16)
if len(sys.argv)>2:
    from season import dates,bounds
    values=[]
    good=True
    for date in dates:
        red,nir,scl=[np.load(Path(sys.argv[2])/(date+'_'+band+'.npy')).astype(float) for band in ('B04','B08','SCL')]
        values.append((nir-red)/np.maximum(nir+red,1))
        good=good&(red>0)&(nir>0)&np.isin(scl,[4,5,6])
    change=(np.min(values[2:],0)-np.max(values[:2],0)>.2)|(np.min(values[:2],0)-np.max(values[2:],0)>.2)
    y,x=np.indices(red.shape)
    rows=np.floor((top-bounds[3]+10*y+5)*4).astype(int)
    cols=np.floor((bounds[0]+10*x+5-left)*4).astype(int)
    overlap=(rows>=0)&(cols>=0)&(rows<len(valid))&(cols<valid.shape[1])&good
    overlap[overlap]=valid[rows[overlap],cols[overlap]]
    print('FAU Sentinel centres',overlap.sum(),'flags',change[overlap].sum())
