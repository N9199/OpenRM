"""Offline UAV comparison. East/south grid at 25 cm. Never upload raster caches."""
import hashlib,json,struct,sys,zlib
from pathlib import Path
import numpy as np
import rasterio as rio
from rasterio.features import rasterize
from rasterio.warp import reproject,Resampling
from scipy import ndimage as nd, signal
import shapely as s

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sources=json.loads((HERE/'sources.json').read_text())
controls=json.loads((HERE/'controls.json').read_text())
baseline=json.loads((ROOT/'data/centro/fau.json').read_text())
P=4


def load(folder,name):
    p=folder/(name+'.tif')
    with p.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==sources[name]['sha256']
    ds=rio.open(p)
    assert ds.crs.to_epsg()==32719
    return ds


def project(ds,aff,shape):
    arr=np.zeros((4,*shape),dtype='uint8')
    win=rio.windows.from_bounds(*rio.transform.array_bounds(*shape,aff),transform=ds.transform)
    # Windowed native reads preserve the validity mask at survey boundaries.
    for i in range(4):
        fn=ds.dataset_mask if i==3 else lambda **kw:ds.read(i+1,**kw)
        a=fn(window=win,boundless=not (win.col_off>=0 and win.row_off>=0 and win.col_off+win.width<=ds.width and win.row_off+win.height<=ds.height))
        reproject(a,arr[i],src_transform=ds.window_transform(win),src_crs=ds.crs,
                  dst_transform=aff,dst_crs=ds.crs,resampling=Resampling.average)
    return arr


def registration(a,b,valid):
    # Fit a translation on alternating 20 m squares. Score unseen squares.
    y,x=np.indices(valid.shape)
    train=((y//80+x//80)%2)==0
    pad=24
    A,B=[nd.gaussian_filter(t[:3].mean(0),2) for t in (a,b)]
    use=nd.minimum_filter(valid,2*pad+1,mode='constant')
    m=use&train
    if min(m.sum(),(use&~train).sum())<1500:return None
    def corr(v,w):
        h,l=v.shape
        return signal.fftconvolve(v,w[::-1,::-1],mode='full')[h-1-pad:h+pad,l-1-pad:l+pad]
    u=(A-A[m].mean())*m
    c=corr(B,u)/np.sqrt((u*u).sum()*np.maximum(1,corr(B**2,m)-corr(B,m)**2/m.sum()))
    dy,dx=np.array(np.unravel_index(c.argmax(),c.shape))-pad
    shifted=np.roll(B,(-dy,-dx),(0,1))
    def score(b):
        k=use&~train
        return round(float(np.corrcoef(A[k],b[k])[0,1]),3)
    before,after=score(B),score(shifted)
    good=after>before+.025 and after>.45 and max(abs(dx),abs(dy))<pad
    return dict(sample_east_m=dx/P,sample_south_m=dy/P,before=before,after=after,apply=bool(good))


def masks(a):
    r,g,b,v=a.astype('i2')
    valid=v>248
    green=valid&(2*g-r-b>20)&(g>r)&(g>37)
    neutral=valid&(np.maximum.reduce([r,g,b])-np.minimum.reduce([r,g,b])<30)&(g>85)&(g<232)
    return valid,green,neutral


def candidates(green,avoid,valid):

    left=green.copy()
    edge=nd.distance_transform_edt(valid)
    result=[]
    # Greedy cover. Radius is image support, never a measured trunk or height.
    for radius in (16,12,9,7):
        y,x=np.mgrid[-radius:radius+1,-radius:radius+1]
        disk=x*x+y*y<=radius**2
        score=signal.fftconvolve(green,disk,mode='same')/disk.sum()
        smooth=nd.gaussian_filter(left.astype(float),radius/2)
        # One local maximum per 2 m tile, then filter by remaining support.
        priority=np.where((score>.65)&~avoid&(edge>radius),smooth,-1)
        peaks=np.zeros_like(valid)
        h,w=(v//8*8 for v in valid.shape)
        ids=priority[:h,:w].reshape(h//8,8,w//8,8).transpose(0,2,1,3).reshape(h//8,w//8,64).argmax(2)
        j,i=np.indices(ids.shape)
        peaks[8*j+ids//8,8*i+ids%8]=True
        peaks&=priority>.25
        for j,i in sorted(np.argwhere(peaks).tolist(),key=lambda p:-score[tuple(p)]):
            if not radius<=j<len(left)-radius or not radius<=i<left.shape[1]-radius:continue
            q=left[j-radius:j+radius+1,i-radius:i+radius+1]
            if (q&disk).sum()<.47*disk.sum():continue
            result.append((i,j,radius))
            q[disk]=False
    return result


def precision(pred,target,valid):
    tp=int((pred&target&valid).sum())
    return [round(100*tp/max(1,int((v&valid).sum())),2) for v in (pred,target,pred|target)]


def packet(circles,shape,step):
    data=struct.pack('<2sBH',b'C1',step,len(circles))
    data+=b''.join(struct.pack('<hhB',round(x/step),round(y/step),round(r/step)) for x,y,r in circles)
    magic,k,n=struct.unpack('<2sBH',data[:5])
    assert magic==b'C1' and len(data)==5+5*n and k in (1,2,4)
    result=np.zeros(shape,bool)
    for x,y,r in struct.iter_unpack('<hhB',data[5:]):
        x,y,r=x*k,y*k,r*k
        a,b=max(0,y-r),max(0,x-r)
        dst=result[a:y+r+1,b:x+r+1]
        j,i=np.ogrid[a:a+len(dst),b:b+dst.shape[1]]
        dst[(j-y)**2+(i-x)**2<=r*r]=True
    return data,result


def run(folder,name,features):
    with load(folder,name) as ds:
        l,b,r,t=ds.bounds
        aff=rio.Affine(.25,0,l,0,-.25,t)
        shape=round((t-b)*P),round((r-l)*P)
        a=project(ds,aff,shape)
    valid,green,neutral=masks(a)

    types={k:[] for k in ['tree','roof','road','path','steps']}
    for oid,k,pts in features:
        if not (l-150<pts[0][0]<r+150 and b-150<pts[0][1]<t+150):continue
        if k=='tree':
            types['tree'].append(s.Point(pts[0]).buffer(1.85*(.82+oid%17/50)))
        elif k=='roof':
            if len(pts)>3 and pts[0]==pts[-1]:types[k].append(s.make_valid(s.Polygon(pts)))
        elif k in ['footway','path','pedestrian','steps','cycleway']:
            types['steps' if k=='steps' else 'path'].append(s.LineString(pts).buffer(1.15))
        elif k in ['residential','primary','secondary','tertiary','service','unclassified']:
            types['road'].append(s.LineString(pts).buffer(3.5))
    def burn(items):
        return rasterize(items,out_shape=shape,transform=aff).astype(bool) if items else np.zeros(shape,bool)
    mask={k:burn(v) for k,v in types.items()}
    old=mask['tree'].copy()
    if name=='fau':
        e,n=baseline['origin']
        old|=burn([s.Point(e+x,n-z).buffer(d) for x,z,d in baseline['canopy']])
    avoid=nd.binary_dilation(mask['roof']|mask['path']|mask['road']|mask['steps']|old,iterations=3)
    circles=candidates(green,avoid,valid)
    data,crown=packet(circles,shape,1)
    new=old|crown
    # Distinguish preselected visual probes from agreement with the colour classifier.
    w,h,yes,no=controls[name]
    def probes(m):
        return [sum(int(m[round(y*shape[0]/h),round(x*shape[1]/w)]) for x,y in p) for p in (yes,no)]
    out=dict(valid_m2=round(valid.sum()/16,1),patches=len(circles),
             baseline=precision(old,green,valid),augmented=precision(new,green,valid),
             probe_before=probes(old),probe_after=probes(new),bytes=len(data),
             compressed=len(zlib.compress(data,9)),transport={})
    for k in (1,2,4):
        blob,decoded=packet(circles,shape,k)
        out['transport'][k]=[len(blob),len(zlib.compress(blob,9)),precision(decoded,crown,valid)[2]]
    for k in (1,2,4):
        hh,ww=np.array(shape)//k*k
        grid=crown[:hh,:ww].reshape(hh//k,k,ww//k,k).mean((1,3))>=.5
        blob=np.packbits(grid).tobytes()
        restored=np.unpackbits(np.frombuffer(blob,'u1'),count=grid.size).reshape(grid.shape)
        full=np.zeros(shape,bool)
        full[:hh,:ww]=restored.repeat(k,0).repeat(k,1)
        out['transport']['grid'+str(k)]=[len(blob),len(zlib.compress(blob,9)),precision(full,crown,valid)[2]]
    # Retain independent support/conflict channels. Repeated contrast is a weak stair cue.
    light=a[:3].mean(0)
    contrast=np.maximum(*[np.abs(nd.sobel(light,axis=ax)) for ax in [0,1]])
    lines=nd.uniform_filter((contrast>125).astype(float),9)>.30
    bright=nd.uniform_filter(neutral.astype(float),5)>.6
    channels=dict(pavement=bright&~(mask['roof']|green),road=bright&mask['road'],
        path=bright&mask['path'],roof=(neutral|((a[0].astype(int)-a[1]>18)&(light>70)))&mask['roof'],
        steps=lines&mask['steps']&~green)
    out['support_m2']={k:round(float((v&valid).sum())/16,1) for k,v in channels.items()}
    out['mapped_m2']={k:round(float((v&valid).sum())/16,1) for k,v in mask.items()}
    coords=[[round(l+(i+.5)/P-baseline['origin'][0],3),round(baseline['origin'][1]-t+(j+.5)/P,3),d/P] for i,j,d in circles]
    # Fit public roof-edge positions to image contrast as a diagnostic only.
    boundary=mask["roof"]^nd.binary_erosion(mask["roof"])
    edges=registration(np.array([boundary.astype(float)]),np.array([np.minimum(contrast,250)]),valid)
    out['osm_edge_test']=edges
    if name=='fau':
        np.savez_compressed(folder/'align.npz',valid=valid,boundary=boundary,contrast=contrast)
    with load(folder,'st8' if name in ('fau','uav2') else 'st9') as ds:
        ref=project(ds,aff,shape)
    shared=valid&masks(ref)[0]
    match=registration(a,ref,shared)
    out['sectra']=match
    if match and match['apply']:
        ref=np.roll(ref,(-round(P*match['sample_south_m']),-round(P*match['sample_east_m'])),(1,2))

    # Require a full 10 m comparison window inside the shared footprint.
    use=nd.minimum_filter(shared,91,mode='constant')
    delta=nd.uniform_filter(green.astype(float)-masks(ref)[1],40)
    out['green_delta_m2']=[round(float((use&(delta*sign>.35)).sum())/16,1) for sign in [-1,1]]
    out["temporal_status"]="review" if match and match["apply"] else "unregistered"
    if name=='uav3':
        with load(folder,'uav0') as ds:
            other=project(ds,aff,shape)
        out['same_day']=registration(a,other,valid&masks(other)[0])
    np.savez_compressed(folder/(name+'-local.npz'),valid=valid,old=old,new=new,green=green,**channels)
    return out,coords


if __name__=='__main__':
    folder=Path(sys.argv[1])
    ref=json.loads((folder/'ref.json').read_text())
    assert ref['source']==baseline['archive']
    stats={}
    for name in sys.argv[2:] or controls:
        stats[name],xy=run(folder,name,ref['features'])
        if name=='fau':(folder/'patches.json').write_text(json.dumps(xy))
        print(name,stats[name],file=sys.stderr,flush=True)
    print(json.dumps(stats,indent=2))
