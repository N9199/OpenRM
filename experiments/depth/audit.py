"""Measure support overlap at native annotation resolution. Never write an image."""
from pathlib import Path
import json,sys
import zlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd

STATIC=[0,1,3,6,11,25,32,38,42,48,52,53,59,61,86,87,93,95,121]
def expand(arr,w,h,mode=Image.Resampling.NEAREST):
    return np.asarray(Image.fromarray(arr).resize((w,h),mode))
def padded(mask,radius):
    return nd.maximum_filter1d(nd.maximum_filter1d(mask,2*radius+1,axis=0),2*radius+1,axis=1)
def rectangular(mask):
    boxes=np.zeros_like(mask)
    for sl in nd.find_objects(nd.label(mask)[0]):boxes[sl]=True
    return boxes


def evaluate(paths):
    totals={}
    times=[]
    people=fg=bg=0
    rng=np.random.default_rng(27122026)
    for path in paths:
        with np.load(path) as sample:
            gt=sample['gt']
            h,w=gt.shape
            labels=expand(sample['ids'],w,h)
            # Bounded display scale for the relative-depth proxy, never metres.
            raw=expand(sample['values'],w,h,Image.Resampling.BILINEAR).clip(0)
            times.append([float(sample['ts']),float(sample['td'])])
        rel=raw/(10+raw)
        sensitive=gt>0
        people+=len(np.unique(gt[sensitive]))
        fg+=int(sensitive.sum())
        bg+=int((~sensitive).sum())
        person=labels==12
        pad=padded(person,round(.03*min(w,h)))
        box=rectangular(pad)
        restricted=box|~np.isin(labels,STATIC)
        for cols in [64,32,16]:
            rows=round(h*cols/w)
            ys=np.arange(rows)*h//rows
            xs=np.arange(cols)*w//cols
            def reduce(op,a):
                return op.reduceat(op.reduceat(a,ys,axis=0),xs,axis=1)
            def full(a):
                return np.repeat(np.repeat(a,np.diff(np.r_[ys,h]),axis=0),np.diff(np.r_[xs,w]),axis=1)
            mean=reduce(np.add,rel)/np.outer(np.diff(np.r_[ys,h]),np.diff(np.r_[xs,w]))
            methods={'coarse':None,'person':person,'pad':pad,'box':box,'static':restricted}
            if cols==32:methods.update(noisy=box,oracle=sensitive)
            for name,deny in methods.items():
                k=f'{cols}-{name}'
                acc=totals.setdefault(k,np.zeros(10))
                ok=np.ones(mean.shape,bool) if deny is None else ~reduce(np.logical_or,deny)
                # Simulate noise only on retained values. No export or re-rolling interface.
                field=mean.copy()
                if name=='noisy':
                    sigma=.01+.04*nd.maximum_filter(~ok,size=3)
                    field[ok]+=rng.normal(size=ok.sum())*sigma[ok]
                field[~ok]=np.nan
                out=full(np.rint(field.clip(0,1)*254)/254)
                released=np.isfinite(out)
                exposed=gt[released&sensitive]
                kept=released&~sensitive
                counts=np.bincount(exposed,minlength=256)
                per=np.bincount(gt.ravel(),minlength=256)
                acc+=[exposed.size,len(np.unique(exposed)),exposed.size>0,kept.sum(),
                      np.abs(out[kept]-rel[kept]).sum(),ok.size,
                      ((counts[1:]>0)&(counts[1:]>=.01*per[1:])).sum(),
                      ((counts[1:]>0)&(counts[1:]>=.10*per[1:])).sum(),
                      ok.sum(),len(zlib.compress(np.where(ok,np.rint(field.clip(0,1)*254),255).astype("u1").tobytes(),9))]
    rows={}
    for k,(leak,n,images,kept,err,cells,n1,n10,valid,packed) in totals.items():
        rows[k]=dict(person_pixels_pct=round(100*leak/fg,4),instances_any=int(n),
                     instances_1pct=int(n1),instances_10pct=int(n10),images_any=int(images),
                     background_kept_pct=round(100*kept/bg,2),relative_mae=round(err/kept,5),
                     mean_zlib_bytes=round(packed/len(paths)),mean_dense_bytes=round(cells/len(paths)),valid_cells=int(valid))
    return dict(images=len(paths),instances=people,median_ms=np.round(np.median(times,axis=0)*1000,1).tolist(),rows=rows)
if __name__=='__main__':
    paths=sorted((Path(sys.argv[1])/'private').glob('*.npz'))
    if len(paths)!=170:raise ValueError('Expected all 170 samples')
    print(json.dumps(evaluate(paths),indent=2))
