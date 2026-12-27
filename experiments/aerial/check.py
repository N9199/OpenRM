"""Compare rendered triangle coverage with independent colour tests inside the reviewed ROI."""
from contextlib import redirect_stdout
import io,json,runpy
from pathlib import Path
import numpy as np
import shapely as s
with redirect_stdout(io.StringIO()) as result:
    d=runpy.run_path(str(Path(__file__).with_name('fau.py')))
root=d['root']
folder=root/'experiments/terrain/generated/centro'
meta=json.loads((folder/'GEDTM30.json').read_text())
assert json.loads((root/'data/centro/fau.json').read_text())==json.loads(result.getvalue())
stream=np.fromfile(folder/'GEDTM30.bin','<f4').reshape(-1,12)
inside=d['inside']
x,z=d['X'][inside],d['Z'][inside]
proxy=d['paved'][inside]
coverage=np.zeros(x.shape,bool)
new=coverage.copy()
offset=0
for kind,n in meta['ranges']:
    if kind in ('road','major','walk','forecourt','cycle','steps','zebra'):
        a=stream[offset:offset+n,:9].reshape(-1,3,3)[:,:,[0,2]]
        hit=(a[:,:,0].max(1)>=x.min())&(a[:,:,0].min(1)<=x.max())&(a[:,:,1].max(1)>=z.min())&(a[:,:,1].min(1)<=z.max())
        shape=s.union_all(s.polygons(a[hit].astype(float)))
        mask=s.contains_xy(shape,x,z)
        if kind=='forecourt':new|=mask
        else:coverage|=mask
    offset+=n
assert offset==len(stream) and not (new&coverage).any()
for label,mask in [('before',coverage),('after',coverage|new)]:
    print(label,'paved',mask.sum(),'neutral hits',(proxy&mask).sum(),'uncovered',(proxy&~mask).sum(),'other pixels',(mask&~proxy).sum())
assert (new&proxy).sum()>1000
