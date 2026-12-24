"""ffmpeg everything to 16 kHz mono int16 .npy.  prep.py <root>"""
import sys,subprocess,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(sys.argv[1]); O=R/"npy"; O.mkdir(exist_ok=True)
fs=[f for d in ("fpvset","batearset","esc/ESC-50-master/audio") for f in sorted((R/d).rglob("*")) if f.suffix.lower() in(".wav",".mp3",".flac",".m4a",".ogg") and ".git" not in f.parts and "synthetic" not in f.parts]
def go(f):
    n=O/("__".join(f.relative_to(R).parts).replace("esc__ESC-50-master__audio","esc")+".npy")
    if n.exists(): return n.name,-1
    p=subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(f),"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True)
    x=np.frombuffer(p.stdout,np.int16)
    if len(x)<16000: return f.name,0
    np.save(n,x); return n.name,len(x)/16000
with ThreadPoolExecutor(8) as ex: r=list(ex.map(go,fs))
for n,s in r:
    if not n.startswith("esc__"): print(f"{n:80s} {s:8.1f}")
print(len(r),"files; failed:",[n for n,s in r if s==0][:20])
