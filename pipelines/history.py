"""Rebuild the 2024 pilot from archived OSM observations; compare mapped sidewalk roles."""
import argparse
import gzip
import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ARCHIVE=ROOT/"data/costanera/240101.ndjson.gz"
sys.path.insert(0,str(ROOT/"core"))
import topology
from rm import Store, encode


def extract(ways):
    # Input is the output of extract.py on the pinned 240101 PBF.
    # Keep potential intersections, including crossing segments without an interior vertex.
    with open(ways,"rb") as source, ARCHIVE.open("wb") as out, gzip.GzipFile(
            fileobj=out,mode="wb",filename="",mtime=0) as compressed:
        for line in source:
            _,tags,points=json.loads(line)
            if not {"building","building:part","highway","waterway","leisure","landuse","natural"} & tags.keys():
                continue
            xs,ys=zip(*points)
            if min(xs)<=351420 and max(xs)>=349920 and min(ys)<=6301903 and max(ys)>=6300403:
                compressed.write(line)


def graph(stamp):
    def load(ext):
        filename=f"{stamp}.{ext}"
        hashes={name:digest for digest,name in (line.split() for line in (ROOT/"core/snapshots.sha256").read_text().splitlines())}
        content=gzip.decompress((ROOT/"core"/(filename+".gz")).read_bytes())
        if hashlib.sha256(content).hexdigest()!=hashes[filename]:
            raise ValueError("snapshot mismatch: "+filename)
        return json.loads(content)
    return topology.Graph(load("walk"),{int(k):v for k,v in load("context").items()})


def selectors():
    old,new=graph("240101"),graph("261225")
    results=[]
    seen=set()
    for way,(ids,points) in old.ways.items():
        for j,(node,(x,y)) in enumerate(zip(ids,points)):
            if abs(x-350670)>750 or abs(y-6301153)>750:continue
            for role in sorted(topology.role(old.ctx[node])):
                if (node,role) in seen:continue
                item=dict(node=node,way=way,x=round(x-350670,2),z=round(6301153-y,2),role=role,state="unbracketed")
                if 0<j<len(ids)-1:
                    record=dict(crs="EPSG:32719",key="way/"+way,shape=dict(type="LineString",coordinates=points))
                    selector=dict(type="rm:between:1",role=role,nodes=ids,index=j,first=j-1,last=j+1)
                    if len(set(ids[j-1:j+2]))==3:
                        result=topology.revisit(record,selector,old,new)
                        item.update(state=result["state"],candidate=result["node"],anchors=[ids[j-1],ids[j+1]])
                        if result["node"] is not None:
                            a,b=new.xy[result["node"]]
                            item.update(targetX=round(a-350670,2),targetZ=round(6301153-b,2))
                seen.add((node,role))
                results.append(item)
    return results


def build(dest):
    if hashlib.sha256(gzip.decompress(ARCHIVE.read_bytes())).hexdigest() != "d58703f71ba9716abd6d4f58e8a22e6f6fd48b2fdde97109217457d4068c572a":
        raise ValueError("unexpected historical source")
    dest.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        shutil.copy(HERE/"scores.csv",tmp)
        env=dict(os.environ,OPENRM_RELEASE="2024-01-01",OPENRM_DATA=str(tmp))
        (tmp/"ways.ndjson").write_bytes(gzip.decompress(ARCHIVE.read_bytes()))
        def run(script,*args,stdout=None):
            subprocess.run([sys.executable,HERE/script,*args],cwd=tmp,env=env,check=True,stdout=stdout)
        run("seed.py")
        run("scene.py","ways.ndjson")
        db=Store()
        db.append(json.loads((tmp/"costanera.jsonl").read_bytes()))
        db.db.close()
        scene=json.loads((tmp/"scene.json").read_bytes())
        assert scene["release"]=="2024-01-01" and len(scene["buildings"])==1387
        shutil.copy(tmp/"scene.json",dest)
        with (dest/"tags.json").open("w") as f:run("tags.py",stdout=f)
    matches=selectors()
    print(Counter(r["state"] for r in matches))
    (dest/"selectors.json").write_text(encode(matches))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-from",type=Path)
    parser.add_argument("--out",type=Path,default=ARCHIVE.parent/"2024")
    args=parser.parse_args()
    if args.archive_from: extract(args.archive_from)
    build(args.out)
