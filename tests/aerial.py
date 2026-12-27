"""Replay, conflict and withdrawal controls without any network or image dependency."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'experiments/terrain'))
from aerial import replay

d=root/'data/centro'
base=json.loads((d/'fau.json').read_text())
src=json.loads((d/'fau-v2.json').read_text())
a,b=map(json.loads,(d/'fau-review.jsonl').read_text().splitlines()[:2])
def undo(e):
    return dict(id='undo-'+e['id'],action='withdraw',target=e['id'],interpretation=e['interpretation'])
assert replay(base,src,[])==base
assert replay(base,src,[a,b,undo(a),undo(b)])==base
one=replay(base,src,[a,b,undo(b)])
assert 'apron' not in one and len(one['patches'])==118
assert 'patches' not in replay(base,src,[a,b,undo(a)])
for events in [[a,a],[b,dict(b,id='alternative')],[undo(a)],[dict(a,scope='navigation')],
               [dict(a,credit='')],[dict(a,interpretation='stale')]]:
    try:replay(base,src,events)
    except ValueError:continue
    raise AssertionError(events)
try:replay(base,dict(src,patches=[]),[a])
except ValueError:pass
else:raise AssertionError('changed evidence')
print('PASS aerial replay, scoped review, conflicts, stale evidence and independent withdrawal')

from surface_review import replay as replay_forms
p=d
base=json.loads((p/'fau.json').read_text())
src=json.loads((p/'fau-surfaces.json').read_text())
a,b=[json.loads(line) for line in (p/'fau-surface-review.jsonl').read_text().splitlines()[:2]]
def undo(e):
    return dict(id='undo-'+e['id'],target=e['id'],action='withdraw',digest=e['digest'])
assert not replay_forms(base,src,[a,b,undo(a),undo(b)])
assert set(replay_forms(base,src,[a,b,undo(a)]))=={'ground'}
assert set(replay_forms(base,src,[a,b,undo(b)]))=={'roofs'}
for record in (dict(a,scope='collision'),dict(a,digest='stale'),undo(a)):
    try:replay_forms(base,src,[record])
    except ValueError:continue
    raise AssertionError(record)
print("PASS separate roof and ground review, stale and navigation rejection")
