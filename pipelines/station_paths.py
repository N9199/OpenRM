"""Audit the DTPM station graph without assigning coordinates to indoor stops."""
from collections import Counter, defaultdict
from hashlib import sha256
import csv
import io
import json
from pathlib import Path
import sys
import zipfile

archive=Path(sys.argv[1])
digest=sha256(archive.read_bytes()).hexdigest()
with zipfile.ZipFile(archive) as z:
    def read(name):
        with z.open(name+".txt") as f:
            return list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
    stops={r["stop_id"]:r for r in read("stops")}
    levels={r["level_id"]:r for r in read("levels")}
    paths=read("pathways")
    feed=read("feed_info")[0]

def station(node):
    seen=set()
    while node in stops:
        if node in seen:raise ValueError("parent cycle")
        seen.add(node)
        if stops[node]["location_type"]=="1":return node
        node=stops[node]["parent_station"]

groups=defaultdict(list)
for node in stops:
    groups[station(node)].append(node)
edges=defaultdict(list)
excluded=0
for p in paths:
    a,b=station(p["from_stop_id"]),station(p["to_stop_id"])
    if a and a==b:edges[a].append(p)
    else:excluded+=1

def summarize(s):
    graph=defaultdict(set)
    lifts={}
    mode=Counter()
    for p in edges[s]:
        a,b=p["from_stop_id"],p["to_stop_id"]
        k=p["pathway_mode"]
        mode[k]+=1
        if k=="1":
            graph[a].add(b)
            if p["is_bidirectional"]=="1":graph[b].add(a)
        if k=="5":lifts[p["pathway_id"]]=(a,b)
    reach={}
    for node in groups[s]:
        if stops[node]["location_type"]!="2":continue
        seen=set()
        todo=[node]
        while todo:
            n=todo.pop()
            if n not in seen:
                seen.add(n)
                todo.extend(graph[n])
        reach[node]=seen
    connections=[]
    for i,pair in lifts.items():
        connections.append(dict(path=i,levels=[stops[n]["level_id"] for n in pair],
            positioned=[bool(stops[n]["stop_lat"] and stops[n]["stop_lon"]) for n in pair],
            via_walkway=[e for e,nodes in reach.items() if nodes.intersection(pair)]))
    return dict(name=stops[s]["stop_name"],entrances=list(reach),modes=mode,lifts=connections,
                levels=sorted({stops[n]["level_id"] for n in groups[s] if stops[n]["level_id"] in levels}))

stations={s:summarize(s) for s in sorted(k for k in groups if k)}
print(json.dumps(dict(feed=feed,sha256=digest,excluded_edges=excluded,stations=stations),ensure_ascii=False,indent=2))
