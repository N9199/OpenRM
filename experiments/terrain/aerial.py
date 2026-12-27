"""Replay a small reviewed, display-only subset of an aerial interpretation."""
from hashlib import sha256
import json


def replay(base,source,events):
    if source['sha256']!=base['sha256'] or source['origin']!=base['origin'] or source['archive']!=base['archive']:
        raise ValueError('unbound survey')
    digest=sha256(json.dumps(source,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    active={}
    seen=set()
    for e in events:
        if e['id'] in seen or e['interpretation']!=digest:
            raise ValueError('review mismatch')
        seen.add(e['id'])
        if e['action']=='withdraw':
            if e['target'] not in active:raise ValueError('unknown withdrawal')
            del active[e['target']]
        elif e['action']=='accept' and e['scope']=='display' and e['credit']==base['credit']:
            if e['kind'] not in ('patches','apron'):raise ValueError('unknown scope')
            active[e['id']]=e
        else:
            raise ValueError('unapproved decision')
    out=dict(base)
    if not active:return out
    kinds=set()
    for e in active.values():
        k=e['kind']
        if k in kinds:raise ValueError('competing interpretations')
        kinds.add(k)
        if k=='patches':
            excluded=set(e['withhold'])
            if not excluded<=set(range(len(source[k]))):raise ValueError('unknown patch')
            kept=[]
            for i,(x,z,r) in enumerate(source[k]):
                if not (-45<x<112 and 548<z<696 and 1<=r<=4):
                    raise ValueError('outside survey')
                if i not in excluded:kept.append([x,z,r])
            out['patches']=kept
        else:
            if not all(-45<x<112 and 548<z<696 for x,z in source[k]):
                raise ValueError('outside survey')
            out['apron']=source[k]
    out['review']=dict(revision=digest,decisions=list(active),date=source['date'],
                       method=source['method'],scope='display')
    return out


def reviewed(folder,base):
    src=json.loads((folder/'fau-v2.json').read_text())
    return replay(base,src,[json.loads(line) for line in (folder/'fau-review.jsonl').read_text().splitlines()])
