"""Visible surfaces from drone surveys. Roof boundaries here are proposals only."""
import json,sys
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
import shapely as s
from rasterio.features import shapes
from rasterio import Affine
from sites import points,controls,HERE


def classify(d):
    a,valid,roof,hard=(d[k] for k in ('a','valid','roof','hard'))
    rgb=a[:3].astype('f4')
    r,g,b=rgb
    value=rgb.mean(0)
    veg=(2*g-r-b>17)&(g>r)&(g>31)
    canopy=nd.uniform_filter(veg.astype('f4'),7)>.36
    # A conservative local edge adjustment using interior colour as the seed.
    # Occluded pixels remain unresolved. Never move a structural wall from this.
    core=nd.distance_transform_edt(roof)>5
    gap,idx=nd.distance_transform_edt(~(valid&core&~canopy),return_indices=True)
    smooth=np.array([nd.gaussian_filter(v,1.5) for v in rgb])
    diff=np.max(np.abs(smooth-smooth[:,idx[0],idx[1]]),axis=0)
    beyond=nd.distance_transform_edt(~roof)
    supported=(diff<26)&(gap<15)&(beyond<=8)&(value>60)&~hard
    proposed=valid&~canopy&((roof&(core|(diff<62)))|supported)
    proposed=nd.binary_closing(proposed,iterations=2)&valid&~canopy
    # Only expand from mapped pavement. Disconnected patios are review-only.
    neutral=(rgb.max(0)-rgb.min(0)<35)&(value>68)&(value<237)&~veg
    seed=nd.uniform_filter(neutral.astype('f4'),5)>.61
    allowed=valid&~canopy&~proposed&~roof
    openarea=nd.binary_opening(seed&allowed,iterations=2)
    linked=nd.binary_propagation(hard&allowed,mask=nd.binary_closing(openarea,iterations=3)|hard)
    ground=(hard|((nd.distance_transform_edt(~hard)<40)&linked&openarea))&allowed
    patio=openarea&~ground
    return proposed,ground,patio,canopy&valid


def score(mask,y,x,truth,label):
    pred=mask[y,x]&(truth!='?')
    actual=truth==label
    hit=int((pred&actual).sum())
    return [hit,int((pred&~actual).sum()),int((~pred&actual).sum()),round(100*hit/max(1,int((actual|pred).sum())),1)]


def regions(binary,transform):
    for geom,v in shapes(binary.astype('uint8'),mask=binary,transform=transform):
        poly=s.make_valid(s.geometry.shape(geom))
        for p in s.get_parts(poly):
            if p.geom_type=='Polygon' and p.area>=4:yield p.simplify(.42)


def run(folder):
    labels=json.loads((HERE/'surface-labels.json').read_text())
    stats={}
    for index,k in enumerate(controls):
        d=dict(np.load(folder/(k+'-site.npz')))
        roof,hard,patio,canopy=classify(d)
        y,x=points(d['valid'],index).T
        truth=np.array(list(''.join(labels[k])))
        assert len(truth)==80 and set(truth)<=set('rpo?')
        transform=Affine(.25,0,float(d['left'])-347720,0,.25,6299180-float(d['top']))
        scores={}
        for key,m,c in [('roof',roof,'r'),('hard',hard,'p')]:
            old=d[key]
            scores[key]=[score(v,y,x,truth,c) for v in [old,m]]
        scores['usable']=int((truth!='?').sum())
        result={}
        for kind,mask in [('extension',roof&~d['roof']),('paving',hard&~d['hard']),('patio',patio),('green',canopy&~d['hard']&~d['roof'])]:
            parts=sorted(regions(mask,transform),key=lambda p:-p.area)
            scores[kind]=[len(parts),round(sum(p.area for p in parts),1)]
            result[kind]=[s.geometry.mapping(p) for p in parts]
        (folder/(k+'-regions.json')).write_text(json.dumps(result))
        np.savez_compressed(folder/(k+'-result.npz'),roof=roof,hard=hard,patio=patio,canopy=canopy)
        stats[k]=scores
        print(k,scores,file=sys.stderr,flush=True)
    print(json.dumps(stats,indent=2))


if __name__=='__main__':run(Path(sys.argv[1]))
