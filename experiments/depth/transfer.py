"""Controlled depth release experiment. Coordinates are in 1/16 m pixels."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import zlib
import numpy as np
from scipy.ndimage import binary_dilation
from receiver import receive

ROOT = Path(__file__).resolve().parent
Y,X = np.indices((64,128))
SIZES = (128,64,32,16)


def scene(seed, side, present):
    rng = np.random.default_rng(seed)
    def rect(cx,cy,w,h):
        return (abs(X-cx)<=w)&(abs(Y-cy)<=h)
    wall = np.zeros(X.shape,dtype=int)
    wall[rect(rng.integers(32,49),48,rng.integers(7,12),18)] = rng.integers(14,31)
    wall[rect(rng.integers(80,96),31,rng.integers(9,16),rng.integers(8,12))] = rng.integers(11,21)
    plate = rect(rng.integers(30,97),10,6,3)
    # Occluder at 6 m projects onto an 8 m reference plane.
    p = round(63.5 + (4*rng.integers(-7,8)-side*16)/3)
    person = present & (rect(p,39,5,10)|((X-p)**2+(Y-25)**2<=14)|
                        rect(p-3,55,1,6)|rect(p+3,55,1,6))
    observed = np.where(person,-100,np.where(plate,-8,wall))
    return wall,person,plate,observed


def box(mask):
    out = np.zeros_like(mask)
    if mask.any():
        y,x = np.where(mask)
        out[y.min():y.max()+1,x.min():x.max()+1]=True
    return binary_dilation(out,np.ones((7,7),bool))


def packets(person,plate,obs,side):
    blocked = box(person)|box(plate)
    for name,mask in [('camera',np.zeros_like(person)),('relative',np.zeros_like(person)),
                      ('outline',person|plate),('boxes',blocked),('miss',box(plate))]:
        for n in SIZES:
            k = 128//n
            def blocks(a):
                return a.reshape(n//2,k,n,k)
            grid = np.rint(blocks(obs).mean((1,3))+127).astype('u1')
            hidden = blocks(mask).any((1,3))
            grid[hidden]=255
            if name=='camera':
                grid=np.roll(grid,-side*16//k,axis=1)
                grid[:,slice(-16//k,None) if side==1 else slice(0,16//k)]=255
            yield f'{name}-{n}', b'R1'+bytes([int(name!='camera'),n])+grid.tobytes()
    yield "fit", fit_packet(obs,blocked)


def fit_packet(obs,blocked):
    fit = bytearray(b'R1\x02\x02')
    for i in range(2):
        use = ~blocked & (obs>=10) & (X//64==i)
        y,x=np.where(use)
        # A failed fit deliberately abstains. Count this as an observable event.
        if not len(x):
            return None
        fit.extend([round(v*10/16) for v in (x.min(),x.max()+1,y.min(),y.max()+1)])
        fit.append(round(np.median(obs[use])))
    return bytes(fit)


def releases(seed,side,present):
    _,person,plate,obs=scene(seed,side,present)
    yield from packets(person,plate,obs,side)
    _,other,_,second=scene(seed,-side,present)
    hidden=box(person)|box(plate)
    unavailable=hidden & (box(other)|box(plate))
    yield "pair",fit_packet(np.where(hidden,second,obs),unavailable)


def iou(a,b):
    return (a&b).sum()/max(1,(a|b).sum())


def run():
    rows={}
    examples={}
    with tempfile.TemporaryDirectory() as tmp, subprocess.Popen(
            [sys.executable,'-I',str(ROOT/'receiver.py')],cwd=tmp,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE) as server:
        for seed in range(32):
            for side in [-1,1]:
                prior=dict(releases(seed,-side,False))
                for present in [False,True]:
                    wall,person,plate,obs=scene(seed,side,present)
                    for name,packet in releases(seed,side,present):
                        assert packet is not None, "abstention requires a separate leakage assessment"
                        server.stdin.write(packet.hex().encode()+b" "+prior[name].hex().encode()+b'\n')
                        server.stdin.flush()
                        reply=server.stdout.readline()
                        assert reply, "receiver exited"
                        raw=np.frombuffer(bytes.fromhex(reply.decode()),'u1')
                        pred=raw[:8192].reshape(wall.shape).astype(int)-127
                        human,sign=np.unpackbits(raw[8192:-2]).reshape(2,*wall.shape).astype(bool)
                        guess=int(raw[-2])-1
                        known=pred!=128
                        opening=known & (pred>=10)
                        stats=dict(bytes=len(packet),compressed=len(zlib.compress(packet,9)),
                                   support=known.mean(),opening=iou(opening,wall>=10),
                                   change=float(bool(raw[-1])==present),presence=float(human.any()==present),plate=iou(sign,plate),
                                   mae_cm=2*np.abs(pred[known]-wall[known]).mean())
                        if present:
                            stats.update(detected_change=float(raw[-1]),person=iou(human,person),side=float(guess==side) if guess else .5,
                                         exposed=(person&known).sum()/person.sum() if name not in ('fit','pair') else 0)
                        for key,v in stats.items():
                            rows.setdefault(name,{}).setdefault(key,[]).append(v)
                        if present and side==1 and seed==3:
                            truth=person+2*plate
                            examples[name]=[a.astype('u1').tobytes().hex() for a in
                                            (wall>=10, opening, ~known, truth, human+2*sign)]
        server.stdin.close()
        assert server.wait()==0
    return {name:{k:round(float(np.mean(v)),5) for k,v in row.items()}
            for name,row in rows.items()},examples


def check(rows):
    for n in SIZES:
        for mode in ['outline','boxes']:
            assert rows[f'{mode}-{n}']['exposed']==0
        assert rows[f'miss-{n}']['exposed']>.95
        assert rows[f'camera-{n}']['side']==1
        assert rows[f'relative-{n}']['bytes']==4+n*n//2
    assert rows['fit']['opening']>.85 and rows['fit']['person']==0
    assert rows['fit']['bytes']==14 and rows['fit']['presence']==.5
    assert rows["pair"]["opening"]>.93 and rows["pair"]["change"]<.65
    assert rows['boxes-32']['presence']>.95
    good=dict(packets(*scene(0,1,True)[1:],1))
    for packet in [good['fit'],good['relative-32']]:
        for invalid in [packet+b'GPS',packet[:-1],b'R2'+packet[2:],packet[:2]+b'\xff'+packet[3:],b'R1\x02\x02'+bytes(10)]:
            try:
                receive(invalid)
            except ValueError:
                continue
            raise AssertionError("unexpected field or malformed packet")
    saved=json.loads((ROOT/'transfer.json').read_text())
    assert saved.keys()==rows.keys()
    for name,row in rows.items():
        assert saved[name].keys()==row.keys()
        for k,v in row.items():
            assert abs(saved[name][k]-v)<=(3 if k=='compressed' else 0), (name,k,v)


if __name__=='__main__':
    rows,examples=run()
    if '--check' in sys.argv:
        check(rows)
        print('PASS 128 trials × 22 policies, malformed packets, leakage and utility baselines')
    else:
        print(json.dumps(rows,indent=2))
