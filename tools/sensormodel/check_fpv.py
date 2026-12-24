"""Why does the stock detector miss the FPV clip? Clean clip, no added noise: what does each rule see?"""
import sys,numpy as np
from detector_sim import *
for n,p in (("fpv",sys.argv[1]),("mini",sys.argv[2])):
    x=load(p); rows=[]
    k0=int(np.ceil(180/BIN)); k1=int(np.floor(2400/BIN))
    for s in range(0,len(x)-N,1024):
        P=psd(x[s:s+N]); k=k0+int(np.argmax(P[k0:k1+1])); pk=P[k]
        rows.append((k*BIN,pk/P[1:].mean(),P[2*k-2:2*k+3].max()/pk,(P[min(3*k-2,512):3*k+3].max()/pk if 3*k<513 else 0)))
    r=np.array(rows); ok2=r[:,2]>=.07; ok3=r[:,3]>=.035
    print(f"{n}: frames {len(r)}  peak tone median {np.median(r[:,0]):.0f} Hz  snr median {np.median(r[:,1]):.0f}x  2nd harmonic passes {ok2.mean():.0%}  3rd passes {ok3.mean():.0%}  both {np.mean(ok2&ok3):.0%}  clean-clip alarm: {batear(x)}")
print("\nrange = where the drone falls to (background + threshold). spreading only, no ground or wind loss, so an upper bound")
for lab,src in (("Mini-class, 70 dBA at 3.3 ft (EASA)",70),("FPV, 85 dBA (site's low estimate)",85),("FPV, 95 dBA (site's high estimate)",95)):
    for bg in (35,45,55):
        print(f"{lab:38s} background {bg}: "+"  ".join(f"{t:+d} dB: {10**((src-bg-t)/20)*3.28:6.0f} ft" for t in (10,-4,-10)))
