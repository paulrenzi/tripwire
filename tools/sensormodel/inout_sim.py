"""Can the net tell a drone flying IN from one flying OUT? One mic per dart; no array, no compass.

Darts stand in a row, every other one pushed FORWARD by `stag` feet. Each dart logs the loudness of the
drone's comb once a second. The base fits a straight, steady flight to the loudness of the 3-6 darts that
heard it, and reads the sign of the speed across the row. Straight row (stag 0) is the control: it must
come out at a coin toss. US units in, metres inside.   python inout_sim.py
"""
import numpy as np
from scipy.optimize import least_squares
FT=.3048; rng=np.random.default_rng(3)
def levels(p,t,xy):
    x0,y0,vx,vy,h,L=p
    d2=(x0+vx*t[:,None]-xy[None,:,0])**2+(y0+vy*t[:,None]-xy[None,:,1])**2+h*h
    return L-10*np.log10(d2)
def trial(hear,space,stag,jit,out,dt=1.0):
    n=9; xy=np.stack([(np.arange(n)-4)*space,np.where(np.arange(n)%2,stag,0.)],1)
    v=rng.uniform(40,80)*.44704; a=np.radians(rng.uniform(-60,60)); s=1 if out else -1
    vx,vy=v*np.sin(a),s*v*np.cos(a); h=rng.uniform(50,165)*FT
    x0=rng.uniform(-.5,.5)*space; t=np.arange(-20,20,dt)+rng.uniform(0,dt)
    p=(x0,0,vx,vy,h,0.); clean=levels(p,t,xy); floor=-20*np.log10(hear)
    # slow swings the darts share (throttle), and a separate error per dart per second (gusts, ground), and per-mic offset
    meas=clean+rng.normal(0,2,(len(t),1))+rng.normal(0,jit,clean.shape)+rng.normal(0,1.5,(1,n))
    ok=meas>floor
    if (ok.any(0)).sum()<1: return None
    if (ok.any(0)).sum()<3: return 'few'
    best={}
    for sg in (1,-1):
        c=[]
        for ax in (-.9,0,.9):
            def res(q):
                m=levels((q[0],0,q[1],sg*np.exp(q[2]),q[3],q[4]),t,xy)
                return np.concatenate([np.where(ok,(meas-m)/jit,np.maximum(0,(m-floor)/jit)).ravel(),[(q[3]-33)/15,(np.hypot(q[1],np.exp(q[2]))-27)/8]])
            r=least_squares(res,[0,27*np.sin(ax),np.log(27*np.cos(ax)),33,0],loss='soft_l1',max_nfev=25); c.append(r.cost)
        best[sg]=min(c)
    return (best[1]<best[-1])==out
if __name__=='__main__':
    N=60
    print('hear ft  spacing ft  stagger ft  error dB | right way  too few darts to say')
    for hear,space in ((330,330),(400,400),(400,330)):
        for stag in (0,65,130,200):
            for jit in (3.,5.):
                r=[trial(hear*FT,space*FT,stag*FT,jit,bool(i%2)) for i in range(N)]; few=sum(x=='few' for x in r); g=[x for x in r if x in(True,False)]
                print(f'{hear:7d}{space:12d}{stag:12d}{jit:10.0f} | {np.mean(g) if g else 0:8.0%}  {few/N:8.0%}',flush=True)
