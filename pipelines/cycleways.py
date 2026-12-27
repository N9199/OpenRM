"""Audit the SECTRA archive without importing planned lines as built paths."""
from collections import defaultdict
import hashlib
import sys

from pyproj import Transformer
import shapefile
import shapely as s

with open(sys.argv[1],"rb") as archive:
    assert hashlib.file_digest(archive,"sha256").hexdigest()=="fee9f56af235df02dd6ce11ff0a002858899dc38c72da42d444f16b357405997"

extent=s.box(350670-750,6301153-750,350670+750,6301153+750)
utm=Transformer.from_crs(3857,32719,always_xy=True)
bounds=Transformer.from_crs(32719,3857,always_xy=True).transform_bounds(*extent.bounds)
by_stage=defaultdict(list)
with shapefile.Reader(sys.argv[1]) as source:
    for item in source.iterShapeRecords(bbox=bounds):
        line=s.geometry.shape(item.shape.__geo_interface__)
        clipped=s.transform(line,utm.transform,interleaved=False).intersection(extent)
        if clipped.length<=0:continue
        r=item.record
        print(r.IDENTIFICA,r.EJE_VIA,r.ETAPA,r.EMPLAZA_TE,round(clipped.length,1))
        if r.IDENTIFICA in ("131230016","131230042"):
            entrance=s.Point(350670+300.7,6301153+8.5)  # Scene stair endpoint
            print(r.INICIO,r.FIN,round(entrance.distance(clipped),1),"m from Tobalaba A")
        by_stage[r.ETAPA].append(clipped)
for stage,lines in sorted(by_stage.items()):
    print(stage,len(lines),round(s.union_all(lines).length,1),"m in pilot")
