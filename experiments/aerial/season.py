"""Fixed December pairs, Earth Search Sentinel-2 L2A COGs. Sample only the pilot."""
import concurrent.futures, json, sys
from pathlib import Path
import numpy as np
import rasterio as rio
import rasterio.warp
from rasterio.windows import from_bounds
from rasterio.enums import Resampling

dates=['S2B_19HCC_20221214_0_L2A','S2B_19HCC_20221224_0_L2A',
       'S2B_19HCC_20251218_0_L2A','S2C_19HCC_20251223_0_L2A']
bounds=(346720,6298180,348720,6300180)
# CC ends at 6300040. Use CD instead for full coverage if needed.
bounds=(346720,6298180,348720,6300040)
def read(key):
    scene,band=key
    cache=folder/(scene+'_'+band+'.npy')
    if not cache.exists():
        url=f'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/19/H/CC/{scene[10:14]}/12/{scene}/{band}.tif'
        with rio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='50',GDAL_HTTP_MAX_RETRY='2'):
            with rio.open(url) as ds:
                assert ds.crs.to_epsg()==32719 and ds.res[0]==(20 if band=='SCL' else 10)
                w=from_bounds(*bounds,ds.transform)
                a=ds.read(1,window=w,out_shape=(186,200),resampling=Resampling.nearest)
                np.save(cache,a)
    return np.load(cache,allow_pickle=False).astype(float)

if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        arrays=list(pool.map(read,[(d,b) for d in dates for b in ['B04','B08','SCL']]))
    # Earth Search has already applied BOA offsets on all four pinned items.
    red,nir,scl=np.array(arrays).reshape(4,3,186,200).transpose(1,0,2,3)
    valid=((red>0)&(nir>0)&np.isin(scl,[4,5,6])).all(axis=0)
    ndvi=(nir-red)/np.maximum(nir+red,1)
    # Require separation even for the least favourable cross-year pairing.
    gain=ndvi[2:].min(0)-ndvi[:2].max(0)
    loss=ndvi[:2].min(0)-ndvi[2:].max(0)
    change=np.where(valid,(gain>.2).astype(int)-(loss>.2).astype(int),0)
    from scipy.ndimage import label
    features=[]
    for sign in (-1,1):
        labels,n=label(change==sign)
        for i in range(1,n+1):
            m=labels==i
            if m.sum()<4:continue
            y,x=np.nonzero(m)
            row,col=min(zip(y,x),key=lambda p:(p[0]-y.mean())**2+(p[1]-x.mean())**2)
            features.append(dict(type='Feature',properties=dict(
                direction='gain' if sign==1 else 'loss',cells=int(m.sum()),
                medians=np.median(ndvi[:,m],axis=1).round(3).tolist()),
                geometry=rio.warp.transform_geom('EPSG:32719','EPSG:4326',dict(
                    type='Point',coordinates=[float(bounds[0]+10*col+5),float(bounds[3]-10*row-5)]),precision=7)))
    features.sort(key=lambda f:-f['properties']['cells'])
    print(json.dumps(dict(type='FeatureCollection',scenes=dates,valid=int(valid.sum()),
        tested=valid.size,flags=int(np.count_nonzero(change)),
        credit='Contains modified Copernicus Sentinel data 2022, 2025 via Earth Search',
        features=features),indent=2))
