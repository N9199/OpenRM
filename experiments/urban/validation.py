"""Replay on private OpenAerialMap surveys. Output in metric east/south offsets."""
import json,sys
from pathlib import Path
import cv2 as cv
import numpy as np
import shapely as s
import rasterio as rio
from scipy import ndimage as nd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'aerial'))
from survey import load,controls,HERE
from sites import points
from surfaces import score

cv.setNumThreads(1)
folder=Path(sys.argv[1])
labels=json.loads((HERE/'surface-labels.json').read_text())
def graph(ds,roof,ground):
    # Native segments over an overlapping tile halo. Sample membership every 25 cm.
    lines,paint=[],[]
    core=nd.distance_transform_edt(roof)>3
    detector=cv.createLineSegmentDetector()
    for y in range(0,ds.height,1200):
        for x in range(0,ds.width,1200):
            l,t=max(0,x-96),max(0,y-96)
            w=rio.windows.Window(l,t,min(x+1296,ds.width)-l,min(y+1296,ds.height)-t)
            g=cv.cvtColor(ds.read([1,2,3],window=w).transpose(1,2,0),cv.COLOR_RGB2GRAY)
            radius=round(.24/ds.res[0])
            bright=cv.morphologyEx(g,cv.MORPH_TOPHAT,cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*radius+1,)*2))
            n,ids,stats,_=cv.connectedComponentsWithStats(((bright>48)&(g>172)).astype('uint8'))
            for i,(a,b,u,v,count) in enumerate(stats[1:],1):
                if count<35 or max(u,v)*ds.res[0]<.8:continue
                yy,xx=np.nonzero(ids[b:b+v,a:a+u]==i)
                (cx,cy),(du,dv),angle=cv.minAreaRect(np.float32(np.c_[xx,yy]))
                length,width=np.array(sorted((du,dv),reverse=True))*ds.res[0]
                if not (.07<=width<=.36 and length>=.9 and length>5*width and count>.45*du*dv):continue
                if not (x<=cx+l+a<x+1200 and y<=cy+t+b<y+1200):continue
                p=(cv.boxPoints(((cx,cy),(du,dv),angle))+[l+a+.5,t+b+.5])*ds.res
                j,k=(p.mean(0)*4).astype(int)
                if k<ground.shape[0] and j<ground.shape[1] and ground[k,j]:paint.append(p.round(3).tolist())
            seg=detector.detect(g)[0]
            if seg is None:continue
            for row in seg.reshape(-1,4):
                if np.hypot(*(row[:2]-row[2:]))*ds.res[0]<3:continue
                p=(row.reshape(2,2)+[l+.5,t+.5])
                cx,cy=p.mean(0)
                if not (x<=cx<x+1200 and y<=cy<y+1200):continue
                p*=ds.res
                j,k=(np.linspace(*p,round(np.linalg.norm(p[1]-p[0])*4))*4).astype(int).T
                if k.max()<core.shape[0] and j.max()<core.shape[1] and core[k,j].all():lines.append(s.LineString(p))
    net=s.union_all(lines,grid_size=.25)
    return [list(e.coords) for e in s.get_parts(net) if e.length],paint

def shadows(roof,valid,gray,green,day):
    # Coarse one-metre fit, aggregate heights only. Solar noon +/- 4 hours.
    roof,valid,gray,green=[m[::4,::4] for m in (roof,valid,gray,green)]
    use=valid&~roof&~green
    target=gray<np.percentile(gray[use],25)
    y,x=np.indices(use.shape)
    train=(x//20+y//20)%2==0
    masks=[use&train,use&~train]
    def scores(m):
        return [round(100*np.sum(m&target&q)/max(1,np.sum((m|target)&q)),2) for q in masks]
    lat,dec=np.deg2rad([-33.44,23.44*np.sin(2*np.pi*(284+day)/365)])
    trials=[]
    for hour in range(-60,61,5):
        h=np.deg2rad(hour)
        up=np.sin(lat)*np.sin(dec)+np.cos(lat)*np.cos(dec)*np.cos(h)
        dx=np.cos(dec)*np.sin(h)/up
        dy=(np.cos(lat)*np.sin(dec)-np.sin(lat)*np.cos(dec)*np.cos(h))/up
        m=np.zeros_like(roof)
        for z in range(1,41):
            i,j=round(dx*z),round(dy*z)
            m|=cv.warpAffine(roof.astype('uint8'),np.float32([[1,0,i],[0,1,j]]),roof.shape[::-1]).astype(bool)
            if z in [4,7,10,15,20,30,40]:trials.append([hour,z,*scores(m)])
    base=max((r for r in trials if r[1]==7),key=lambda r:r[2])
    best=max((r for r in trials if r[0]==base[0]),key=lambda r:r[2])
    return [base,best]

with rio.open(folder/'temporal.tif') as google:
    for index,key in enumerate(controls):
        d=dict(np.load(folder/(key+'-site.npz')))
        roof,hard,valid=[d[k] for k in ('roof','hard','valid')]
        r,g,b=d['a'][:3].astype('f4')
        gray=(r+g+b)/3
        green=(2*g-r-b>17)&(g>r)
        neutral=(np.ptp(d['a'][:3],axis=0)<35)&(gray>65)&(gray<233)&~green
        paved=(nd.uniform_filter(neutral.astype('f4'),5)>.65)&valid&~roof
        fringe=nd.binary_propagation(hard&paved,mask=paved)&(nd.distance_transform_edt(~hard)<=16)&~hard
        ground=hard|fringe
        y,x=points(valid,index).T
        truth=np.array(list(''.join(labels[key])))
        with load(folder,key) as ds:
            coords=[(ds.bounds.left+(i+.5)/4,ds.bounds.top-(j+.5)/4) for j,i in zip(y,x)]
            present=np.array([v[0] for v in google.sample(coords,indexes=[2])])>=.65
            net,paint=graph(ds,roof&valid,ground&valid)
        test=roof.copy()
        test[y,x]=present
        union=score(roof|test,y,x,truth,'r')
        result=dict(union=union,roof=[score(m,y,x,truth,'r') for m in (roof,test)],hard=[score(m,y,x,truth,'p') for m in (hard,ground)],
                    shadow=shadows(roof,valid,gray,green,[308,347,295,347][index]),
                    edges=len(net),paint=len(paint),area=float(fringe.sum()/16))
        print(key,result,flush=True)
        np.save(folder/(key+'-fringe.npy'),fringe)
        (folder/(key+'-urban.json')).write_text(json.dumps(dict(result=result,lines=net,paint=paint,origin=[float(d['left']),float(d['top'])])))
