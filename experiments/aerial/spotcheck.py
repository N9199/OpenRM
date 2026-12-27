"""Independent of the green threshold. Display raw, uniformly sampled locations."""
import json,sys
from pathlib import Path
import numpy as np
from survey import HERE,controls,packet

folder=Path(sys.argv[1])
labels=json.loads((HERE/'labels.json').read_text()) if (HERE/'labels.json').exists() else {}
for k,name in enumerate(controls):
    with np.load(folder/(name+'-local.npz')) as d:
        valid,old,new=[d[m] for m in ('valid','old','new')]
    rng=np.random.default_rng(27122026+k)
    pts=np.argwhere(valid)
    pts=pts[rng.choice(len(pts),48,replace=False)]
    if name=='fau':
        data=HERE.parents[1]/'data/centro'
        src=json.loads((data/'fau-v2.json').read_text())
        skip=set(json.loads((data/'fau-review.jsonl').read_text().splitlines()[0])['withhold'])
        circles=[(round((x+44.13)*4-.5),round((z-548.96)*4-.5),round(4*r)) for i,(x,z,r) in enumerate(src['patches']) if i not in skip]
        _,patches=packet(circles,valid.shape,1)
        new=old|patches
    if name in labels:
        truth=''.join(labels[name])
        assert len(truth)==len(pts)
        print(name,truth.count('1'),truth.count('?'))
        for view in (old,new):
            counts={k:0 for k in ['TP','FP','FN','TN']}
            for (j,i),label in zip(pts,truth):
                if label=='?':continue
                key=('T' if bool(view[j,i])==(label=='1') else 'F')+('P' if view[j,i] else 'N')
                counts[key]+=1
            print(counts)
    if '--inspect' in sys.argv:
        from PIL import Image,ImageDraw
        import rasterio as rio
        sheet=Image.new('RGB',(8*94,6*94))
        with rio.open(folder/(name+'.tif')) as ds:
            for j,(y,x) in enumerate(pts):
                a,b=(x+.5)/4/ds.res[0],(y+.5)/4/ds.res[1]
                w=6/ds.res[0]
                arr=ds.read(window=rio.windows.Window(a-w/2,b-w/2,w,w),out_shape=(3,92,92),boundless=True)
                tile=Image.fromarray(arr.transpose(1,2,0))
                ImageDraw.Draw(tile).ellipse((40,40,52,52),outline='#fa33e6')
                sheet.paste(tile,(j%8*94,j//8*94))
        sheet.save(folder/(name+'-spots.jpg'),quality=92)
