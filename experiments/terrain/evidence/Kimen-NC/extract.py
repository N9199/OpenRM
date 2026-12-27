"""Run with uv run --with pymupdf python extract.py /path/to/2017-report.pdf
Extracts printed values and visible plot data only. See README.md for attribution and limits.
"""
import csv, hashlib, sys, unicodedata
from pathlib import Path
import pymupdf

src = Path(sys.argv[1])
if hashlib.sha256(src.read_bytes()).hexdigest() != '73f260835be3fb7e0d225a1e0db5eb9f91f16c8ccaf8af55331d3f8f4eacba20':
    raise ValueError("This extractor is calibrated for the March 2017 Kimen PDF only")
out = Path(__file__).resolve().parent
doc = pymupdf.open(src)
lines = unicodedata.normalize('NFC', doc[21].get_text('text')).splitlines()
names = ['Tajamar oriente','Tajamar poniente','Los Leones','Suecia','Padre Letelier']
rows=[]
for name in names:
    i=lines.index(name)
    rows.append([name]+[float(v) for v in lines[i+1:i+7]])
assert all(590<v<630 for row in rows for v in row[1:])
assert all(row[j+3]>row[j] for row in rows for j in (1,2,3))

# Figure 22, coordinates in PDF points. Use major grid lines, then check
# against the independent table. Restrict to the labeled 0-600 m axis.
drawings=doc[48].get_drawings()
gx=[p.x for _,p,_ in drawings[1]['items']]
gy=[p.y for _,p,_ in drawings[3]['items']]
assert len(gx)==13 and len(gy)==7
def x(p): return 600*(p.x-gx[0])/(gx[-1]-gx[0])
def z(p): return 602+12*(p.y-gy[0])/(gy[-1]-gy[0])
bed=drawings[11]
assert bed['color']==(0.,0.,0.) and len(bed['items'])==338
points=[(round(x(p),2),round(z(p),2)) for _,p,_ in bed['items'] if 0<=x(p)<=600]
assert len(points)==39 and all(a[0]<b[0] for a,b in zip(points,points[1:]))
for row,d in zip(rows[2:],drawings[12:15]):
    _,a,b=d['items'][0]
    assert abs(row[2]-z(a))<0.001 and abs(row[5]-z(b))<0.001
    sta,h=min(points,key=lambda pt:abs(pt[0]-x(a)))
    assert abs(sta-x(a))<0.01
    row.extend([sta,h])
for row in rows[:2]:row.extend(['',''])
with (out/'bridges.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['bridge','girder_south_m','girder_center_m','girder_north_m','grade_south_m','grade_center_m','grade_north_m','fig22_station_m','fig22_model_bed_m'])
    writer.writerows(rows)
with (out/'bed.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['fig22_station_m','model_center_bed_m'])
    writer.writerows(points)

# The same center bed appears in both bank figures. Check the scale and offset
# independently on each page before taking the dashed black bank line.
for page,offset,side,figure in [(55,3,'south',29),(61,0,'north',35)]:
    d=doc[page].get_drawings()[offset:]
    assert f'Figura {figure}:' in doc[page].get_text()
    gx=[p.x for _,p,_ in d[1]['items']]
    gy=[p.y for _,p,_ in d[3]['items']]
    def level(p):
        return 602+2*(len(gy)-1)*(p.y-gy[0])/(gy[-1]-gy[0])
    assert len(gx)==13
    for (s,h),(_,p,_) in zip(points,d[11]['items']):
        assert abs(s-x(p))<0.01 and abs(h-level(p))<0.01
    assert d[12]['color']==(0.,0.,0.) and '99628' in d[12]['dashes']
    bank=[(round(x(p),3),round(level(p),2)) for _,p,_ in d[12]['items'] if 0<=x(p)<=600]
    with (out/(side+'.csv')).open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow([f'fig{figure}_station_m',side+'_bank_m'])
        writer.writerows(bank)
    print(side,len(bank),bank[0],bank[-1],sum(a[0]>=b[0] for a,b in zip(bank,bank[1:])))
