"""Build an offline demonstration. Only the synthetic scene and aggregate results are included."""
import base64,json,sys
from pathlib import Path
from geometry import simulate

root=Path(__file__).resolve().parent
cases={}
for cols in (16,32,64,128):
    for method in ('none','outline','box'):
        for noisy in (0,1):
            for miss in (0,1):
                field,metrics=simulate(cols,method,noisy,miss,42)
                cases[f'{cols}-{method}-{noisy}-{miss}']=[base64.b64encode(field.tobytes()).decode(),metrics]
html=(root/'template.html').read_text()
for name,data in [('CASES',cases),('BENCH',json.loads((root/'penn.json').read_text())),('GEOM',json.loads((root/'geometry.json').read_text()))]:
    html=html.replace('__'+name+'__',json.dumps(data,separators=(',',':')))
Path(sys.argv[1]).write_text(html)
