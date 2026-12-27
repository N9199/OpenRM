"""Combine the frozen survey output with a separately traced hardscape proposal."""
import json,sys
from pathlib import Path
base=json.loads((Path(__file__).resolve().parents[2]/'data/centro/fau.json').read_text())
source={k:base[k] for k in ['sha256','archive','origin','date','credit','source']}
# Manual FAU trace in native pixels, west apron and connecting corner.
outline=[(770,1740),(970,1630),(1090,1640),(1140,1740),(1230,1800),
         (1360,2110),(1460,2230),(1260,2390),(1020,2110),(940,2000)]
source['apron']=[[round(x*.05-44.13,2),round(y*.05+548.96,2)] for x,y in outline]
source['patches']=json.loads(Path(sys.argv[1]).read_text())
source['method']='FAU v2 · 25 cm colour support, symbolic vegetation clusters and manually traced west apron'
print(json.dumps(source,ensure_ascii=False,separators=(',',':')))
