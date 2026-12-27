"""Generate two archive query polygons and a Spanish correspondence pack. No network."""
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from pyproj import Transformer

areas={'FAU':(347675,6298485,347832,6298632),'Costanera':(349920,6300403,351420,6301903)}
to_geo=Transformer.from_crs(32719,4326,always_xy=True)
to_grid=Transformer.from_crs(4326,32719,always_xy=True)
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
def write(archive,name,content):
    archive.writestr(ZipInfo(name,(2026,12,27,0,0,0)),content,compress_type=ZIP_DEFLATED)

with ZipFile(out/'OpenRM-elevation-requests.zip','w') as pack:
    write(pack,'Solicitudes.md',Path(__file__).with_name('access-es.md').read_bytes())
    for name,(a,b,c,d) in areas.items():
        corners=[(a,b),(c,b),(c,d),(a,d),(a,b)]
        coords=' '.join('%.9f,%.9f,0'%to_geo.transform(x,y) for x,y in corners)
        xml=f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>OpenRM {name}</name><Polygon><outerBoundaryIs><LinearRing><coordinates>{coords}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></Document></kml>'
        path=out/(name+'.kmz')
        with ZipFile(path,'w') as z:write(z,'doc.kml',xml)
        with ZipFile(path) as z:
            ring=ET.fromstring(z.read('doc.kml')).find('.//{*}coordinates').text.split()
            assert len(ring)==5 and ring[0]==ring[-1]
            for point,original in zip(ring,corners):
                restored=to_grid.transform(*map(float,point.split(',')[:2]))
                assert max(abs(x-y) for x,y in zip(original,restored))<.001
        write(pack,path.name,path.read_bytes())
