"""Private Google Open Buildings and Microsoft footprint comparison subset."""
import csv,gzip,hashlib,json,sys
import shapely as s
from pyproj import Transformer

project=Transformer.from_crs(4326,32719,always_xy=True)
def local(p):
    a=s.transform(p,project.transform,interleaved=False)
    return s.transform(a,lambda xy:(xy-[347720,6299180])*[1,-1]).buffer(0)
def keep(x,y):return -70.661<=x<=-70.614 and -33.456<=y<=-33.430

def extract(google,ms):
    with open(ms,'rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()=='6e2519bb4f6647a22057f8e1c6a071112e0f7211d074682594e020f865ab816e'
    records=[]
    with open(google) as f:
        for row in csv.DictReader(f):
            if not keep(float(row['longitude']),float(row['latitude'])):continue
            p=local(s.from_wkt(row['geometry']))
            if p.geom_type=='Polygon':records.append(['g',row['full_plus_code'],float(row['confidence']),s.to_wkt(p,rounding_precision=2)])
    for line in gzip.open(ms):
        if b'-70.6' not in line or b'-33.4' not in line:continue
        obj=json.loads(line)['geometry']
        if obj['type']!='Polygon' or not keep(*obj['coordinates'][0][0]):continue
        p=local(s.geometry.shape(obj))
        if p.geom_type=='Polygon':records.append(['m',hashlib.sha256(line).hexdigest()[:16],0,s.to_wkt(p,rounding_precision=2)])
    print(json.dumps(records,separators=(',',':')))

if __name__=='__main__':extract(*sys.argv[1:])
