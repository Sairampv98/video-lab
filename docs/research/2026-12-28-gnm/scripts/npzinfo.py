import sys, numpy as np, time, resource
for p in sys.argv[1:]:
    t=time.time(); z=np.load(p, allow_pickle=False)
    print('==', p)
    tot=0
    for k in z.files:
        a=z[k]; tot+=a.nbytes
        print(f'  {k:50s} {str(a.shape):28s} {a.dtype}' + (f'  {a.tolist()}' if a.size<6 else ''))
    print('  bytes in memory', tot/1e6, 'MB; load', round(time.time()-t,2),'s')
print('maxrss MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
