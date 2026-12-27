"""Count pilot coverage before matching Microsoft Global ML Building Footprints."""
import gzip
import hashlib
import json
import sys
from pyproj import Transformer

with open(sys.argv[1],"rb") as source:
    assert hashlib.file_digest(source,"sha256").hexdigest()=="6e2519bb4f6647a22057f8e1c6a071112e0f7211d074682594e020f865ab816e"
utm=Transformer.from_crs(4326,32719,always_xy=True)
count=positive=0
with gzip.open(sys.argv[1]) as stream:
    for line in stream:
        f=json.loads(line)
        lon,lat=f["geometry"]["coordinates"][0][0]
        if not (-70.616<lon<-70.596 and -33.427<lat<-33.410):
            continue
        x,y=utm.transform(lon,lat)
        if max(abs(x-350670),abs(y-6301153))<=750:
            count+=1
            positive+=int(f["properties"].get("height",-1)>0)
print("First vertices in pilot",count,"positive heights",positive)
