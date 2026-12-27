"""Replay display decisions without geometry dependencies."""
from hashlib import sha256
import json

def replay(base,src,events):
    for key in ('origin','sha256','archive','date','credit'):
        if base[key]!=src[key]:raise ValueError('aerial source mismatch')
    token=sha256(json.dumps(src,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    seen=set()
    active={}
    for e in events:
        if e['digest']!=token or e['id'] in seen:raise ValueError('stale or duplicate review')
        seen.add(e['id'])
        if e['action']=='withdraw':
            if e['target'] not in active:raise ValueError('invalid withdrawal')
            del active[e['target']]
        elif e['action']=='accept' and e['scope']=='display' and e['kind'] in ('roofs','ground'):
            active[e['id']]=e['kind']
        else:raise ValueError('unreviewed scope')
    if len(set(active.values()))!=len(active):raise ValueError('conflicting decisions')
    return {k:src[k] for k in active.values()}


def read(folder,base):
    src=json.loads((folder/'fau-surfaces.json').read_text())
    return replay(base,src,[json.loads(l) for l in (folder/'fau-surface-review.jsonl').read_text().splitlines()])
