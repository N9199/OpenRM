"""Check synthetic masks, byte counts, and aggregate invariants."""
from geometry import simulate,depth,sensitive,missed,H,W
from pathlib import Path
import json
import numpy as np

for cols in [16,32,64,128]:
    for method in ['box','outline','none']:
        for miss in [False,True]:
            clean,stats=simulate(cols,method,False,miss,0)
            noisy,_=simulate(cols,method,True,miss,42)
            assert clean.nbytes==stats['size']==cols*cols*3//4
            assert np.array_equal(clean==255,noisy==255)
            exposed=clean.repeat(W//cols,0).repeat(W//cols,1)!=255
            if method!='none':
                assert not np.any(exposed & sensitive & ~missed)
                assert bool(np.any(exposed & missed))==miss
            else:
                assert exposed.all()
root=Path(__file__).parent
result=json.loads((root/'penn.json').read_text())
assert (result['images'],result['instances'])==(170,423)
rows=result['rows']
for n in [16,32,64]:
    stages=[rows[f'{n}-{s}'] for s in ('coarse','person','pad','box','static')]
    for a,b in zip(stages,stages[1:]):
        for key in ('person_pixels_pct','background_kept_pct','instances_any','valid_cells'):
            assert a[key]>=b[key]
assert rows['32-oracle']['instances_any']==0
assert rows['32-box']['person_pixels_pct']==rows['32-noisy']['person_pixels_pct']
assert rows['32-noisy']['relative_mae']>rows['32-box']['relative_mae']
print('PASS masks and missing detections, payload size, monotonic support, perfect-label control, noise')
