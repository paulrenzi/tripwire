"""Port of the firmware's harmonic detector (audio_processor.c + audio_task.c) run on the
site's own drone clips in noise. Answers: at what signal-to-noise does it alarm, and how far is that?
Usage: detector_sim.py <fpv.wav> <mini.wav>   (16 kHz mono)"""
import sys, wave, numpy as np
from concurrent.futures import ProcessPoolExecutor
FS=16000; N=1024; BIN=FS/N; W=0.5*(1-np.cos(2*np.pi*np.arange(N)/(N-1)))
F=np.fft.rfftfreq(N,1/FS)
def aw(f):
    f2=np.maximum(f,1e-3)**2
    ra=(148693636.0*f2*f2)/((f2+424.36)*np.sqrt((f2+11599.29)*(f2+544496.41))*(f2+148693636.0))
    return ra*1.2589
def load(p):
    w=wave.open(p); x=np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768.; return x
def filt(x,g):
    X=np.fft.rfft(x); return np.fft.irfft(X*g(np.fft.rfftfreq(len(x),1/FS)),len(x))
def dba(x): return 10*np.log10(np.mean(filt(x,aw)**2)+1e-20)
def noise(rng,n,kind):
    x=rng.standard_normal(n)
    if kind=="calm":   g=lambda f:1/np.sqrt(np.maximum(f,20))            # pink rural background
    if kind=="wind":   g=lambda f:1/np.sqrt(np.maximum(f,20))+60*(1/np.maximum(f,20))**1.0*(f<400) # plus low-frequency mic wind noise
    return filt(x,g)
def psd(fr): return np.abs(np.fft.rfft(fr*W))**2
def batear(x,hop=N+1600):
    """Frame of 64 ms, then a 100 ms delay, as the firmware runs. Returns first alarm time or None."""
    ema=0.; on=0; k0=int(np.ceil(180/BIN)); k1=int(np.floor(2400/BIN))
    for s in range(0,len(x)-N,hop):
        P=psd(x[s:s+N]); nf=P[1:].mean(); k=k0+int(np.argmax(P[k0:k1+1])); pk=P[k]; snr=pk/nf; ok=False
        if snr<4: c=0.
        else:
            h2=P[2*k-2:2*k+3].max()/pk; h3=P[min(3*k-2,512):3*k+3].max()/pk if 3*k<513 else 0
            if h2>=.07 and h3>=.035: ok=True; c=min(1,snr/25*np.sqrt(h2*h3))
            else: c=min(.99,min(1,snr/40)*max(h2/.07,h3/.035))
        ema=.25*(c if ok else min(c,.15))+.75*ema
        if ok and ema>=.30:
            on+=1
            if on>=2: return s/FS
        else: on=0
    return None
# Better detector: whiten each bin against a local median, average ~1 s of log spectra, sum a harmonic comb.
K=np.arange(int(120/BIN*4),int(900/BIN*4)+1)/4.0
def comb(x,hop=512,avg=32):
    n=(len(x)-N)//hop; S=np.array([psd(x[i*hop:i*hop+N]) for i in range(n)])
    out=[]
    for i in range(0,n-avg+1,avg//2):
        m=S[i:i+avg].mean(0); L=10*np.log10(m+1e-20)
        pad=np.pad(L,20,mode="edge"); med=np.median(np.lib.stride_tricks.sliding_window_view(pad,41),axis=1)
        R=np.clip(L-med,-3,12)
        best=max(np.mean([R[int(round(h*k))] for h in range(1,9) if h*k<500]) for k in K)
        out.append(best)
    return np.array(out)
def job(a):
    name,x,kind,snr,seed,thr=a
    rng=np.random.default_rng(seed); n=FS*6
    s0=rng.integers(0,max(1,len(x)-n)); s=np.resize(x[s0:s0+n],n)
    nz=noise(rng,n+0,kind); g=10**((dba(nz)+snr-dba(s))/20) if snr>-900 else 0
    y=nz+g*s
    return name,kind,snr,batear(y) is not None,bool((comb(y)>thr).any()),comb(y).max()
if __name__=="__main__":
    clips={"fpv":load(sys.argv[1]),"mini":load(sys.argv[2])}
    with ProcessPoolExecutor(max_workers=8) as ex:
        base=list(ex.map(job,[("none",clips["fpv"],k,-999,s,0.) for k in("calm","wind") for s in range(60)],chunksize=5))
        thr=max(b[5] for b in base)+0.15
        print("noise-only: Batear false alarms %d/120; comb threshold set at %.2f dB (above all 120 noise runs)"%(sum(b[3] for b in base),thr))
        jobs=[(n,x,k,snr,1000+s,thr) for n,x in clips.items() for k in("calm","wind") for snr in range(-18,31,4) for s in range(16)]
        res=list(ex.map(job,jobs,chunksize=8))
    snrs=range(-18,31,4); print("share of 6 s windows that alarm, by drone level minus background (dBA)")
    print("%-22s"%"",*["%5d"%s for s in snrs])
    for n in clips:
        for k in("calm","wind"):
            for lab,i in(("Batear",3),("comb",4)):
                print("%-22s"%f"{n} {k} {lab}",*["%5.2f"%np.mean([r[i] for r in res if r[0]==n and r[1]==k and r[2]==s]) for s in snrs])
