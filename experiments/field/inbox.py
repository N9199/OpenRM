"""Exercise OpenRM's private v2 inbox and uncertain line-of-sight checks."""
import hashlib,json,sqlite3,sys,zipfile
from pathlib import Path
import numpy as np
import shapely as sh
import pillow_heif
from replay import ingest
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'pipelines'))
import field

# Manually reviewed subject lists. Frame ordinals are private replay keys.
samples={
  30:(37356526,['overhanging roof','recessed facade']),
  46:(None,['stairs','solid side wall']),
  48:(None,['stairs','side wall','gate across landing']),
  50:(None,['concrete soffit','vertical support']),
  51:(None,['bridge edge','support','boundary wall']),
  53:(None,['elevated crossing','road underneath']),
  64:(None,['arched facade','tree occlusion']),
  88:(None,['two residential towers','repeating windows']),
  108:(1180651120,['paved court','low red wall','basketball backboard']),
  109:(1180651120,['paved court','perimeter opening']),
  116:(1180651120,['goal','basketball backboard','red perimeter wall']),
  130:(None,['stairs','sloping paved path']),
  131:(None,['side walls','raised path']),
  151:(37356526,['covered route','yellow markings','open plaza beyond']),
  152:(37356526,['paving','yellow markings','roof edge']),
  154:(37356526,['open plaza','palm trees']),
  159:(None,['curved corner','stacked windows']),
  167:(565884108,['church facade','bell tower']),
  168:(565884108,['red facade','bell tower'])}

def bundle(n,frame):
    stamp,_,file,item,_=frame
    with zipfile.ZipFile(file) as z:raw=z.read(item)
    w,h=pillow_heif.open_heif(raw).size
    target,claims=samples[n]
    subjects=[];observations=[]
    for i,label in enumerate(claims):
        key=f'obj{i}'
        subjects.append(dict(id=key,label=label,selectors=['scene']))
        observations.append(dict(id=f'obs{i}',subject=key,selectors=['scene'],property='description',
                                 value=label,basis='visible',uncertainty='Scale and precise position unresolved'))
    return dict(kind='openrm:field:2',id=f'replay-{n}',area='centro' if target else None,
                release='2026-12-25' if target else None,target=dict(type='way',id=target) if target else None,
                source='private review',observed=stamp[:10].replace(':','-'),rights='private',
                asset=dict(type='photo',sha256=hashlib.sha256(raw).hexdigest(),width=w,height=h,viewpoint='street'),
                activity=dict(method='visual_review',agent='OpenRM trial'),
                selectors=[dict(id='scene',type='whole',coordinates=None)],subjects=subjects,observations=observations)

def sensitivity(frames):
    folder=root/'experiments/terrain/generated/centro'
    rows=json.loads((folder/'scene.json').read_text())['buildings']
    heights=json.loads((folder/'shell.json').read_text())['temporal']
    footprints=[sh.Polygon(np.array(r[4])/10).buffer(0) for r in rows]
    tree=sh.STRtree(footprints)
    # Approximate roof and base image fractions along the central column.
    for n,a,b,ratio in [(64,.08,.83,.75),(159,.16,.94,4/3)]:
        x,z,h,uncertainty=frames[n-1][-1]
        focal=np.hypot(1,ratio)*26/np.hypot(36,24)
        spread=np.arctan((.5-a)/focal)-np.arctan((.5-b)/focal)
        targets=[]
        for dx,dz in [(0,0)]+[(uncertainty*np.cos(t),uncertainty*np.sin(t)) for t in np.arange(8)*np.pi/4]:
            pt=sh.Point(x+dx,z+dz)
            for yaw in (h,h-10,h+10):
                angle=np.radians(yaw)
                ray=sh.LineString([pt,(pt.x+np.sin(angle)*100,pt.y-np.cos(angle)*100)])
                hits=sorted((pt.distance(ray.intersection(footprints[i])),rows[i][0])
                            for i in tree.query(ray,predicate='intersects'))
                targets.append(next((i for d,i in hits if d>0),None))
                if len(targets)==1:
                    dist,i=next(pair for pair in hits if pair[0]>0)
                    estimate=lambda d:1.65+d*np.tan(spread-np.arctan(1.65/d))
                    print('frame, candidate, Google, nominal, stress range, inside footprint',
                          n,i,heights[str(i)],round(estimate(dist),1),
                          [round(estimate(max(1,dist+s*uncertainty)),1) for s in (-1,1)],hits[0][0]==0)
        print('same candidate across 27 poses',targets.count(targets[0]))

if __name__=='__main__':
    frames=ingest(sys.argv[1:])
    assert len(frames)==168
    notes=[bundle(n,frames[n-1]) for n in samples]
    db=sqlite3.connect(':memory:')
    for _ in range(2):
        field.ingest(db,notes)
        counts=[db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('assets','notes','observations')]
        assert counts==[len(notes),len(notes),sum(len(v[1]) for v in samples.values())]
        print('assets, submissions, observations',counts)
    sensitivity(frames)
    import subprocess
    subprocess.run(['node',str(Path(__file__).with_name('placement.mjs'))],
                   input=json.dumps([r[-1][:2] for r in frames]),text=True,check=True)
