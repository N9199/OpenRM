"""Read the aggregate pair log from standard input. Pixel errors are rounded."""
import sys
import numpy as np
assert sys.stdin.readline().strip()=='entries, unique 324 168'
a=np.loadtxt(sys.stdin,ndmin=2)
assert a.shape[1]==6 and np.isfinite(a).all()
passed=(a[:,3]>=20)&(np.min(a[:,4:],axis=1)<=1.5)
print('solves, selected pairs, pair-local points',len(a),int(passed.sum()),int(a[passed,3].sum()))
print('median held-out error before / proposed',np.median(a[:,4:],axis=0))
print('better, tied, worse',*(int(op(a[:,5],a[:,4]).sum()) for op in [np.less,np.equal,np.greater]))
