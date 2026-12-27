"""Windowed, pinned Google Open Buildings Temporal v1 reads for Santiago."""
from pathlib import Path
import concurrent.futures,sys,subprocess,re,os
import tifffile
import rasterio
from rasterio.windows import from_bounds
BASE='https://storage.googleapis.com/open-buildings-temporal-data/v1/geotiffs/9662c_2023_06_30/'
tiles=[('tile_uC5JezMZfDo.tif',1212951152),('tile_TS3_b5IzBc8.tif',1964982221)]
root=Path(sys.argv[1])
def get(job):
    url,path,start,end=job
    cache=root/f'{path.name}-{start}-{end}'
    if not cache.exists():
        tmp=str(cache)+'.tmp'
        subprocess.run(['curl','--max-time','100','--retry','3','-fsSL','-D',tmp+'.head','-r',f'{start}-{end-1}',url,'-o',tmp],check=True)
        assert f'bytes {start}-{end-1}/{path.stat().st_size}' in Path(tmp+'.head').read_text()
        assert os.stat(tmp).st_size==end-start
        os.replace(tmp,cache)
    with path.open('r+b') as f:
        f.seek(start)
        f.write(cache.read_bytes())
jobs=[]
for name,size in tiles:
    target=root/('sparse-'+name)
    with target.open('wb') as f:f.truncate(size)
    get((BASE+name,target,0,65536))
    with rasterio.open(target) as ds:
        win=from_bounds(345960,6297400,349700,6300200,ds.transform)
        print(ds.bounds,win,flush=True)
    with tifffile.TiffFile(target) as src:
        p=src.pages[0]
        for band in (1,2):
            for j in range(max(0,int(win.row_off//512)),min(49,int((win.row_off+win.height)//512)+1)):
                a=band*2401+j*49+int(win.col_off//512)
                b=band*2401+j*49+int((win.col_off+win.width)//512)
                start=p.dataoffsets[a]
                end=p.dataoffsets[b]+p.databytecounts[b]
                jobs.append((BASE+name,target,start,end))
print(len(jobs),sum(b-a for _,_,a,b in jobs),flush=True)
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    list(pool.map(get,jobs))
from rasterio.merge import merge
datasets=[rasterio.open(root/('sparse-'+n)) for n,_ in tiles]
merge(datasets,bounds=(345960,6297400,349700,6300200),indexes=[2,3],output_count=2,dst_path=root/'temporal.tif',dst_kwds=dict(compress='deflate',tiled=True))
