"""Additional transport control on the two reviewed pavement outlines."""
import json,struct,sys,zlib
from pathlib import Path

import shapely as s
from shapely.affinity import translate

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/terrain'))
from aerial import reviewed
folder=ROOT/'data/centro'
base=reviewed(folder,json.loads((folder/'fau.json').read_text()))


def decode(blob):
    if len(blob)<5:raise ValueError('short')
    magic,n,k=struct.unpack('<2sBH',blob[:5])
    if magic!=b'P1' or n<3 or k not in (10,25,50,100) or len(blob)!=5+n*4:
        raise ValueError('polygon')
    poly=s.Polygon([(x*k/100,y*k/100) for x,y in struct.iter_unpack('<hh',blob[5:])])
    if not poly.is_valid:raise ValueError('invalid ring')
    return poly


def arm(ring):
    x,y=ring[0]
    ref=translate(s.Polygon(ring),-x,-y)
    for k in [10,25,50,100]:
        blob=struct.pack('<2sBH',b'P1',len(ring),k)
        blob+=b''.join(struct.pack('<hh',round((a-x)*100/k),round((b-y)*100/k)) for a,b in ring)
        pred=decode(blob)
        for bad in (blob+b'GPS',blob[:-1]):
            try:decode(bad)
            except ValueError:continue
            raise AssertionError('length mismatch')
        print(k,len(blob),len(zlib.compress(blob,9)),round(100*ref.intersection(pred).area/ref.union(pred).area,3),
              round(ref.hausdorff_distance(pred),3))


if __name__=='__main__':
    for key in ['forecourt','apron']:
        print(key,'cm bytes zlib IoU% Hausdorff_m')
        arm(base[key])
