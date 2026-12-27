"""Check whether mapped wall lines coincide with visible colour boundaries."""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates

def run(folder):
    rows=json.loads((folder/'survey-walls.json').read_text())['ways']
    for key in ('fau','uav0','uav2','uav3'):
        d=np.load(folder/(key+'-site.npz'))
        valid=d['valid']
        rgb=d['a'][:3].astype(float)
        origin=np.array([d['left']-347720,6299180-d['top']])
        lines=set()
        samples=[]
        im=Image.fromarray(rgb.astype('uint8').transpose(1,2,0))
        pen=ImageDraw.Draw(im)
        for i,v,t,p in rows:
            for a,b in zip(np.array(p),np.array(p[1:])):
                length=np.linalg.norm(b-a)
                if length<1:continue
                u=(b-a)/length
                n=np.array([-u[1],u[0]])
                centres=a+np.arange(.5,length,1)[:,None]*u
                offsets=np.array([-3,0,3])[:,None]+[-.5,.5]
                coords=((centres[:,None,None,:]+offsets[:,:,None]*n-origin)*4-.5)
                q=np.moveaxis(coords[...,::-1],-1,0)
                keep=map_coordinates(valid.astype('uint8'),q,order=0).all(axis=(1,2))
                if not keep.any():continue
                lines.add(i)
                colours=np.stack([map_coordinates(c,q,order=1) for c in rgb],axis=-1)
                contrast=np.abs(colours[:,:,0]-colours[:,:,1]).mean(axis=-1)
                samples.extend(contrast[keep])
                for c in coords[keep,1]:
                    pen.line([tuple(pt) for pt in c],fill='yellow')
        print(key,len(lines),len(samples),end=' ')
        if samples:
            a=np.array(samples)
            print('contrast',np.round(a.mean(0),1).tolist(),'wins',int((a[:,1]>a[:,[0,2]].max(1)).sum()))
            im.save(folder/(key+'-walls.png'))
        else:print('no comparison')

if __name__=='__main__':run(Path(sys.argv[1]))
