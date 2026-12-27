"""Export review masks and matched diagnostics for all four surveys."""
import sys,json
from pathlib import Path
import cv2 as cv
import numpy as np
import rasterio as rio
from rasterio.windows import from_bounds

root=Path(sys.argv[1])
for mode in ('before','after'):(root/("v6"+mode)).mkdir(exist_ok=True)
with rio.open(root/'temporal.tif') as ds:
    for name in ('fau','uav0','uav2','uav3'):
        d=np.load(root/(name+'-site.npz'))
        u=json.loads((root/(name+'-urban.json')).read_text())
        img=d['a'][:3][::-1].transpose(1,2,0).copy()
        img[~d['valid']]=(54,48,33)
        h,w=img.shape[:2]
        x,y=u['origin']
        window=from_bounds(x,y-h/4,x+w/4,y,ds.transform)
        present=ds.read(2,window=window,out_shape=(h,w))>=.65
        additional=present&d['valid']&~d['roof']
        np.save(root/(name+'-additional.npy'),additional)
        for mode in ['before','after']:
            a=img.copy()
            m=d['hard']&d['valid']
            a[m]=a[m]*.6+np.array([255,164,55])*.4
            cv.drawContours(a,cv.findContours(d['roof'].astype('uint8'),cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[0],-1,(255,255,232),2)
            if mode=='after':
                a[additional]=a[additional]*.49+np.array([65,92,255])*.51
                m=np.load(root/(name+'-fringe.npy'))
                a[m]=a[m]*.35+np.array([126,255,63])*.65
                for k,c in [('lines',(0,207,255)),('paint',(205,52,255))]:
                    for line in u[k]:cv.polylines(a,[np.int32(np.array(line)*4)],k=='paint',c,3,cv.LINE_AA)
            scale=min(1100/w,690/h)
            a=cv.resize(a,(round(w*scale),round(h*scale)))
            out=np.full((690,1100,3),(54,48,33),np.uint8)
            j,i=(690-len(a))//2,(1100-a.shape[1])//2
            out[j:j+len(a),i:i+a.shape[1]]=a
            cv.imwrite(str(root/("v6"+mode)/('map'+name+'.png')),out)
