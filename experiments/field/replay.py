"""Offline private replay. Outputs aggregate geometry checks only, never the captures."""
import hashlib
from pathlib import Path
import json,sys,zipfile
import cv2 as cv
import numpy as np
import pillow_heif
from PIL import Image
from pyproj import Transformer
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

cv.setNumThreads(1)
cv.setRNGSeed(27)
project=Transformer.from_crs(4326,32719,always_xy=True)
def angle(g,k):
    return sum(float(a)/60**i for i,a in enumerate(g[k]))*(-1 if g[k-1] in ('W','S') else 1)

def ingest(files):
    frames={}
    count=0
    for file in files:
        with zipfile.ZipFile(file) as z:
            for item in z.infolist():
                if item.filename.startswith('__MACOSX/') or not item.filename.lower().endswith('.heic'):continue
                count+=1
                raw=z.read(item)
                digest=hashlib.sha256(raw).digest()
                if digest in frames:continue
                im=pillow_heif.open_heif(raw)
                ex=Image.Exif()
                ex.load(im.info['exif'])
                a=ex.get_ifd(34665)
                g=ex.get_ifd(34853)
                assert g[16]=='T' and a[41989]==26
                x,y=project.transform(angle(g,4),angle(g,2))
                frames[digest]=(a[36867],a.get(37521,''),file,item,[x-347720,6299180-y,float(g[17]),float(g[31])])
    print('entries, unique',count,len(frames))
    return sorted(frames.values(),key=lambda r:r[:2])

def bearings(x,k):
    v=np.c_[x,np.ones(len(x))]@np.linalg.inv(k).T
    return v/np.linalg.norm(v,axis=1)[:,None]

def fit(a,b,k):
    # Withhold every fifth correspondence before fitting the relative pose.
    train=np.arange(len(a))%5!=0
    try:
        E,mask=cv.findEssentialMat(a[train],b[train],k,cv.RANSAC,.999,1.5)
    except cv.error as exc:
        if "solvePoly" not in str(exc):raise
        E,mask=cv.findEssentialMat(a[train],b[train],k,cv.USAC_MAGSAC,.999,1.5)
    if E is None or E.shape!=(3,3):return
    n,R,t,m=cv.recoverPose(E,a[train],b[train],k,mask=mask)
    if n<20:return
    A,B=bearings(a,k),bearings(b,k)
    def error(u,v,r):
        normal=np.cross(u@r.T,t.ravel())
        return k[0,0]*(v*normal).sum(1)/np.maximum(1e-9,np.linalg.norm(normal,axis=1))
    use=np.where(train)[0][m.ravel()>0]
    def res(x):return error(A[use],B[use],Rotation.from_rotvec(x).as_matrix()@R)
    fit=least_squares(res,np.zeros(3),loss='soft_l1',bounds=(-.04,.04))
    best=Rotation.from_rotvec(fit.x).as_matrix()@R
    def test(r):return float(np.median(abs(error(A[~train],B[~train],r))))
    before,after=test(R),test(best)
    if after>before:best=R
    P=k@np.c_[np.eye(3),np.zeros(3)]
    Q=k@np.c_[best,t]
    h=cv.triangulatePoints(P,Q,a[use].T,b[use].T)
    X=h[:3]/h[3:]
    Y=best@X+t
    parallax=np.degrees(np.arccos(np.clip(((A[use]@best.T)*B[use]).sum(1),-1,1)))
    def project(M):
        p=k@M
        return (p[:2]/p[2:]).T
    err=np.maximum(np.linalg.norm(project(X)-a[use],axis=1),np.linalg.norm(project(Y)-b[use],axis=1))
    keep=(X[2]>0)&(Y[2]>0)&(parallax>=2)&(err<2)
    return [len(a),int(keep.sum()),round(before,2),round(after,2)]

def run(frames,pairs):
    detector=cv.SIFT_create(nfeatures=3200)
    cache={}
    def features(i):
        if i not in cache:
            _,_,file,item,_=frames[i-1]
            with zipfile.ZipFile(file) as z:
                im=pillow_heif.open_heif(z.read(item)).to_pillow()
            im.thumbnail((1200,1200))
            gray=np.array(im.convert('L'))
            points,desc=detector.detectAndCompute(gray,None)
            cache[i]=np.float64([p.pt for p in points]),desc,im.size
        return cache[i]
    for i,j in pairs:
        x,f,size=features(i)
        y,g,other=features(j)
        if size!=other:continue
        w,h=size
        focal=np.hypot(w,h)*26/np.hypot(36,24)
        K=np.array([[focal,0,w/2],[0,focal,h/2],[0,0,1]])
        good=[a for a,b in cv.BFMatcher().knnMatch(f,g,k=2) if a.distance<.72*b.distance]
        if len(good)<35:continue
        result=fit(x[[m.queryIdx for m in good]],y[[m.trainIdx for m in good]],K)
        if result:print(i,j,*result,flush=True)

if __name__=='__main__':
    frames=ingest(sys.argv[1:])
    assert len(frames)==168
    assert np.all(np.abs(np.array([r[-1] for r in frames])[:,:2])<1000)
    groups=[(27,32),(34,38),(46,48),(50,53),(87,88),(102,104),(108,109),(113,116),
            (130,132),(139,144),(145,155),(157,161),(167,168)]
    run(frames,[(i,j) for a,b in groups for i in range(a,b) for j in range(i+1,min(i+4,b+1))])
