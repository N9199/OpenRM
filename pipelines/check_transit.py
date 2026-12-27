"""Compare OSM bus references with one DTPM GTFS archive, without merging."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys
import zipfile

from pyproj import Transformer

archive = Path(sys.argv[1])
print("GTFS SHA256",hashlib.sha256(archive.read_bytes()).hexdigest())
to_utm = Transformer.from_crs(4326,32719,always_xy=True)
with zipfile.ZipFile(archive) as feed, feed.open("stops.txt") as stops:
    positions = {}
    entrances = {}
    for r in csv.DictReader(io.TextIOWrapper(stops,encoding="utf-8-sig")):
        key = r["stop_id"]
        if not r["stop_lon"] or not r["stop_lat"]:
            continue
        if key in positions:
            raise ValueError("Duplicate GTFS stop_id "+key)
        east,north = to_utm.transform(float(r["stop_lon"]),float(r["stop_lat"]))
        positions[key] = east-350670,6301153-north
        if r["location_type"]=="2" and max(abs(east-350670),abs(north-6301153))<=750:
            entrances[key]=positions[key]

points = json.loads(Path("data/costanera/transit.json").read_bytes())["points"]
distances = []
refs = set()
for point in points:
    if point["kind"]!="bus":
        continue
    ref = point["tags"].get("ref")
    refs.add(ref)
    if ref not in positions:
        print("OSM alone",ref,point["id"])
        continue
    delta = math.dist((point["x"],point["z"]),positions[ref])
    distances.append(delta)
    if delta>10:
        print("Review",ref,point["id"],round(delta,1))
print("Matched",len(distances),"of",len(refs),"median metres",round(statistics.median(distances),1))
print("Other PC IDs in extent",sorted(k for k,(x,z) in positions.items()
      if k.startswith("PC") and k not in refs and max(abs(x),abs(z))<=750))
print("GTFS entrances",len(entrances))
for key,pos in sorted(entrances.items()):
    nearest,node = min((math.dist(pos,(p["x"],p["z"])),p["id"]) for p in points if p["kind"]=="metro")
    print(key,node,round(nearest,1))
