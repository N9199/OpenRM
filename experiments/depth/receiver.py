"""Synthetic receiver. Current and reference packets per line. No scene inputs."""
import sys
import numpy as np

Y, X = np.indices((64, 128))


def receive(packet):
    if packet[:2] != b'R1' or len(packet) < 4:
        raise ValueError("header")
    kind, n = packet[2:4]
    body = np.frombuffer(packet[4:], dtype=np.uint8)
    if kind == 2:
        if n != 2 or body.size != 10:
            raise ValueError("two fitted openings required")
        relief = np.zeros(X.shape, dtype=int)
        for i, (a,b,c,d,h) in enumerate(body.reshape(2,5).tolist()):
            if not (40*i <= a < b <= 40*(i+1) and 0 <= c < d <= 40 and 10 <= h <= 60):
                raise ValueError("invalid opening")
            region = (5*(2*X+1)//16, 5*(2*Y+1)//16)
            x,y = region
            relief[(x>=a)&(x<b)&(y>=c)&(y<d)] = h
    elif kind in (0,1) and n in (16,32,64,128) and body.size == n*n//2:
        relief = body.reshape(n//2,n).repeat(128//n,0).repeat(128//n,1).astype(int)-127
        if kind == 0:
            # Known width, missing edge on the camera side.
            shift = 16 if (relief[:,:16]==128).sum() > (relief[:,-16:]==128).sum() else -16
            relief = np.roll(relief,-shift,axis=1)
    else:
        raise ValueError("grid")
    # Ignore possible clipping at edges. A hole is itself evidence.
    suspect = ((relief==128)|(relief < -3)) & (X>=16)&(X<112)
    person = suspect & (Y>=20)
    if not person[Y>=32].any():
        person[:] = False
    plate = suspect & (Y<20)
    # Binary template attack. Pedestrian expected near the middle of the wall.
    side = 0
    if kind == 0:
        side = -np.sign(shift)
    elif person.any():
        side = np.sign(63.5-X[person].mean())
    return (relief+127).astype('u1').tobytes()+np.packbits([person,plate]).tobytes()+bytes([int(side)+1])


if __name__ == "__main__":
    for line in sys.stdin:
        current,prior = (bytes.fromhex(v) for v in line.split())
        result = receive(current)
        # A previous clean submission is available for this same anchor.
        # Compare reconstructed opening pixels, ignoring camera clipping.
        def openings(data):
            d = np.frombuffer(data[:8192],dtype='u1').reshape(X.shape)
            return (d>=137)&(d!=255)
        changed = (openings(result) != openings(receive(prior))) & (X>=16)&(X<112)
        print((result+bytes([int(changed.any())])).hex(), flush=True)
