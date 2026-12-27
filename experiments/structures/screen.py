"""Propose gaps. Never promote an external polygon directly to a collision solid."""
from pathlib import Path
import json,gzip,sys
from collections import Counter
import numpy as np
import shapely as s

ROOT=Path(__file__).resolve().parents[2]
data=json.load(gzip.open(ROOT/'data/centro/observations.json.gz'))
scene=json.loads((ROOT/'experiments/terrain/generated/centro/scene.json').read_text())
zone=s.box(-390,315,240,995)


def evidence():
    result=[]
    for i,v,t,p,n in data['ways']:
        if not (t.get('highway') or t.get('building')=='roof'):continue
        h=t.get('highway')
        if t.get('building')=='roof' and n[0]==n[-1]:
            mode='canopy'
            geom=s.Polygon(p).buffer(0)
        else:
            if t.get('bridge','no')!='no':mode='deck'
            elif t.get('tunnel')=='building_passage' or t.get('covered')=='yes':mode='covered'
            elif t.get('tunnel','no')!='no':mode='tunnel'
            elif h in ('steps','corridor','footway','path','pedestrian','cycleway'):mode='path'
            elif h and h not in ('construction','proposed','elevator'):mode='street'
            else:continue
            geom=s.LineString(p)
        result.append((i,mode,geom))
    return result


def get(folder):
    return [(k,i,c,s.from_wkt(w).buffer(0)) for k,i,c,w in json.loads((folder/'struct.json').read_text())]


def candidates(records,bodies,ways,scope):
    local=[(k,i,c,p) for k,i,c,p in records if p.area>=12 and scope.contains(p.centroid)]
    surfaces=[p for p in bodies if p.intersects(scope.buffer(20))]
    known=s.STRtree(surfaces)
    other=[p for k,i,c,p in local if k=='m']
    ms=s.STRtree(other)
    lines=s.STRtree([g for i,mode,g in ways])
    for k,i,c,p in local:
        if k!='g' or c<.799:continue
        overlap=p.intersection(s.union_all([surfaces[j] for j in known.query(p)])).area/p.area
        if overlap>.20:continue
        matches=[other[j] for j in ms.query(p)]
        agree=max((p.intersection(m).area/p.union(m).area for m in matches),default=0)
        w,h=sorted(np.linalg.norm(np.diff(np.asarray(p.minimum_rotated_rectangle.exterior.coords),axis=0),axis=1))[::2]
        crossings={}
        for j in lines.query(p,predicate='intersects'):
            oid,mode,g=ways[j]
            inter=p.intersection(g)
            if (mode=='canopy' and inter.area>.12*p.area) or (mode!='canopy' and inter.length>1):
                crossings.setdefault(mode,[]).append(oid)
        if set(crossings)&{'deck','covered','canopy','tunnel'}:kind='vertical conflict'
        elif crossings or h/w>4 or w<3:kind='review'
        elif agree>=.45 and overlap<.05 and p.area>=25:kind='consensus'
        else:kind='unconfirmed'
        yield dict(id=i,score=c,area=round(p.area,1),xy=np.round(p.centroid.coords[0],1).tolist(),
                   agreement=round(agree,3),overlap=round(overlap,3),kind=kind,crossings=crossings,ring=list(p.exterior.coords[:-1]))


if __name__=='__main__':
    folder=Path(sys.argv[1])
    records=get(folder)
    bodies=[s.Polygon(np.array(r[4])/10).buffer(0) for r in scene['buildings']]
    ways=evidence()
    result=list(candidates(records,bodies,ways,zone))
    print(Counter(r['kind'] for r in result))
    for j,r in enumerate(result):
        if r['kind'] in ['vertical conflict','consensus'] or (-178<r['xy'][0]<-50 and 390<r['xy'][1]<550):
            print(j,r['id'],r['area'],r['xy'],r['agreement'],r['kind'],r['crossings'])
    (folder/'Blist.json').write_text(json.dumps(result))
