"""New York street sensors (SONYC-Backgrounds), Adelaide outdoor recordings and low-flying aircraft (AeroSonicDB) -> npy6."""
import csv, io, subprocess, sys, tarfile, zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
T = Path("C:/Users/paulm/tw-audio"); O = T / "npy6"
def dec(b):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], input=b, capture_output=True); return np.frombuffer(r.stdout, np.int16)
def save(n, x): t = O / (n + ".tmp.npy"); np.save(t, x); t.replace(O / (n + ".npy"))
if "city" in sys.argv:
    G = defaultdict(list)
    with tarfile.open(T / "new/sonycbg/SONYC-Backgrounds.tar.gz") as t: B = [(m.name, t.extractfile(m).read()) for m in t if m.isfile() and m.name.endswith(".wav")]
    with ThreadPoolExecutor(6) as ex:
        for (n, _), x in zip(B, ex.map(lambda q: dec(q[1]), B)): G[Path(n).name.split("_")[0]].append(x)
    for s, v in G.items(): save(f"newyorkcity__sensor{s}", np.concatenate(v))
    print("newyorkcity", len(G), "sensors", round(sum(len(x) for v in G.values() for x in v) / 57.6e6, 2), "h")
if "adelaide" in sys.argv:
    z = zipfile.ZipFile(T / "new/aero/env_audio.zip"); h = 0
    for i in z.infolist():
        if i.filename.endswith(".wav"):
            x = dec(z.read(i))
            for k in range(3): c = x[k * 600 * 16000:(k + 1) * 600 * 16000]; h += len(c) / 57.6e6; save(f"adelaide__{Path(i.filename).stem}_{k}", c)
    print("adelaide", round(h, 2), "h")
if "aero" in sys.argv:
    M = list(csv.DictReader(open(T / "new/aero/sample_meta.csv", encoding="utf-8"))); print(M[0]); z = zipfile.ZipFile(T / "new/aero/audio.zip"); I = {Path(i.filename).name: i for i in z.infolist() if i.filename.endswith(".wav")}; J = [(m, I[m["filename"]]) for m in M if m["filename"] in I]; R = [(m, z.read(i)) for m, i in J]
    with ThreadPoolExecutor(6) as ex:
        for (m, _), x in zip(R, ex.map(lambda q: dec(q[1]), R)): save(f"aero__{'te' if m.get('train-test') == 'test' else 'tr'}__{'plane' if m.get('class') == '1' else 'none'}__{Path(m['filename']).stem[:60]}", x)
    print("aero", len(R), "clips")
