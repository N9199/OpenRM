"""Recreate the unfiltered GEDTM30 window. Record pixel centres through the affine transform."""
import json
from pathlib import Path
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

folder=Path("data/centro")
config=json.loads((folder/"area.json").read_bytes())
x,y=config["origin"]
margin=config["radius"]+100
url="https://opentopography.s3.sdsc.edu/raster/GEDTM30/GEDTM30_be/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif"
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_MULTIRANGE="SERIAL"):
    with rasterio.open("/vsicurl/"+url) as ds:
        bounds=transform_bounds(32719,4326,x-margin,y-margin,x+margin,y+margin)
        window=from_bounds(*bounds,ds.transform).round_offsets().round_lengths()
        result=dict(url=url,transform=list(ds.window_transform(window)),values=ds.read(1,window=window).tolist())
(folder/"elevation.json").write_text(json.dumps(result,separators=(",",":")))
