"""Local benchmark only. Keep the per-image cache private and outside the repository."""
import hashlib,io,sys,time,zipfile
from pathlib import Path
import numpy as np
import onnxruntime as ort
from PIL import Image

folder=Path(sys.argv[1])
cache=folder/'private'
cache.mkdir(mode=0o700,exist_ok=True)
def checked(name,digest):
    path=folder/name
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError(name)
    return str(path)
opts=ort.SessionOptions()
opts.intra_op_num_threads=2
def model(name,sha):
    return ort.InferenceSession(checked(name,sha),opts,providers=['CPUExecutionProvider'])
seg=model('seg.onnx','9a98d6daf3d926869ab8cc4c2ed7374a2bc23b889bb7ca3b0915d15e3c4756bb')
depth=model('depth.onnx','fcf51f1b230362b28690bb9d1809bf0431f29cad20534e3f589bd7285547f20d')
def predict(m,im):
    a=(np.asarray(im,dtype=np.float32)/255-[.485,.456,.406])/[.229,.224,.225]
    start=time.monotonic()
    pred=m.run(None,{'pixel_values':a.transpose(2,0,1)[None].astype('f')})[0][0]
    return pred,time.monotonic()-start
with zipfile.ZipFile(checked('penn.zip','9095a9613c95586f1c7f2a327d454833d16e0f5e17e5f83d35027ffd315b48e2')) as z:
    names=sorted(n for n in z.namelist() if '/PNGImages/' in n and n.endswith('.png'))
    assert len(names)==170
    # Interleave locations to keep partial progress balanced.
    for idx in sorted(range(170),key=lambda i:i%10):
        name=names[idx]
        dest=cache/(Path(name).stem+'.npz')
        if dest.exists(): continue
        im=Image.open(io.BytesIO(z.read(name))).convert('RGB')
        gt=Image.open(io.BytesIO(z.read(name.replace('PNGImages','PedMasks').replace('.png','_mask.png'))))
        assert im.size==gt.size
        labels,ts=predict(seg,im.resize((512,512),Image.Resampling.BILINEAR))
        ids=labels.argmax(axis=0).astype('uint8')
        dims=tuple(max(14,round(37*i/max(im.size))*14) for i in im.size)
        values,td=predict(depth,im.resize(dims,Image.Resampling.BICUBIC))
        assert np.isfinite(values).all()
        np.savez_compressed(dest,gt=np.asarray(gt),ids=ids,values=values,ts=ts,td=td)
        print(idx,im.size,round(ts,3),round(td,3),flush=True)
