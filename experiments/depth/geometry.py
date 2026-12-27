"""Synthetic metric control. All coordinates are camera-relative, in metres."""
import numpy as np
import json
from scipy import ndimage as nd

H,W=288,384
y,x=np.indices((H,W))
f=300
down=(y+.5-H/2)/f
side=(x+.5-W/2)/f
step_z=9.72+.38*np.arange(6)
step_y=np.floor(H/2+f*(1.65-.16*(np.arange(6)+.5))/step_z).astype(int)

def scene():
    # Front-facing central stairway and recessed landing, two side walls and pavement.
    z=np.where(np.abs(12*side)<1.65,14.,12.)
    z=np.where((x<60)&(y>54),9.,z)
    z=np.minimum(z,1.65/np.maximum(down,.0001))
    for i,d in enumerate(step_z):
        height=1.65-d*down
        face=(np.abs(d*side)<1.65)&(height>=.16*i)&(height<.16*(i+1))
        top=(1.65-.16*(i+1))/np.maximum(down,.0001)
        tread=(np.abs(top*side)<1.65)&(top>=d)&(top<=(d+.38 if i<5 else 14.))
        z=np.minimum(z,np.where(face,d,np.where(tread,top,100.)))
    def figure(c,b,s):
        u=(x-c)/s
        v=(y-b)/s
        return ((u*u+(v-13)**2<12**2)|((np.abs(u)<19)&(v>=24)&(v<82))|
                ((np.abs(np.abs(u)-11)<7)&(v>=82)&(v<137)))
    person=figure(111,130,1.)
    missed=figure(308,136,.58)
    plate=(x>=235)&(x<284)&(y>=82)&(y<107)
    image=np.where(person,4.,np.where(missed,6.7,np.where(plate,11.85,z)))
    return image,person,missed,plate

depth,person,missed,plate=scene()
sensitive=person|missed|plate
def simulate(cols,method,noise,miss,seed,shift=0):
    b=W//cols
    mask=person|plate|(missed&~np.bool_(miss))
    if method=="none":mask=mask&False
    if method=="box":
        rect=np.zeros_like(mask)
        for sl in nd.find_objects(nd.label(mask)[0]):rect[sl]=True
        mask=nd.maximum_filter(rect,19)
    # Shift the full frame by a few rows to sample different alignments with the grid.
    rows=np.clip(np.arange(H)-shift,0,H-1)
    def blocks(a):return a[rows].reshape(H//b,b,W//b,b)
    excluded=blocks(mask).any(axis=(1,3))
    a=blocks(depth).mean(axis=(1,3))
    if noise:
        sigma=np.where(nd.maximum_filter(excluded,3),.25,.05)
        a+=np.random.default_rng(seed).normal(size=a.shape)*sigma
    packed=np.rint(a*10).clip(0,254).astype('uint8')
    packed[excluded]=255
    recon=packed.repeat(b,axis=0).repeat(b,axis=1).astype(float)/10
    ok=recon<25.5
    static=ok&~sensitive[rows]
    err=np.abs(recon-depth[rows])
    step_ok=(np.abs(recon[step_y+shift,W//2]-step_z)<=.12)&ok[step_y+shift,W//2]
    return packed,dict(kept=round(100*static.sum()/(~sensitive[rows]).sum(),1),
        exposure=round(100*ok[sensitive[rows]].mean(),2),mae=round(float(err[static].mean()),3),
        steps=int(step_ok.sum()),size=packed.size)

if __name__=='__main__':
    out={}
    for cols in [128,64,32,16]:
        for noise in [False,True]:
            stats=[simulate(cols,'box',noise,False,i,i%24-12)[1] for i in range(96 if noise else 24)]
            out[f'{cols}-{"noise" if noise else "plain"}']={k:round(float(np.mean([s[k] for s in stats])),3) for k in stats[0]}
    print(json.dumps(out,indent=2))
