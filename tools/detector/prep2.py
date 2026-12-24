"""New recordings -> 16 kHz mono int16 .npy in npy2/.   prep2.py <tw-audio>"""
import sys, json, subprocess, numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R = Path(sys.argv[1]); N = R / "new"; O = R / "npy2"; O.mkdir(exist_ok=True)
def dec(f):
    p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True); return np.frombuffer(p.stdout, np.float32)
def save(n, x):
    x = x / max(np.abs(x).max(), 1e-9) * .5; np.save(O / (n + ".npy"), (x * 32767).astype(np.int16)); return n, round(len(x) / 16000, 1)
def salf(f):
    k = {"3p": "mini3pro", "Fp": "djifpv", "Yn": "typhoon", "M3": "m300"}[f.name.split("_")[1]]; return save(f"salford__{k}__" + f.stem, dec(f))
def flac(f): return save("ny__" + f.stem.strip("_"), dec(f))
def vol(f): return save("volanti__" + f.stem, dec(f))
def itu(g):
    k, i, fs = g; xs = [dec(f) for f in fs]; return save(f"itu__{k}__{i:03d}", np.concatenate([x[:8000] for x in xs] + [xs[-1][8000:]]))
J = [(salf, f) for f in sorted((N / "salford").glob("Ed_*.wav")) if f.stem[-1] in ("357" if "_Fp_" in f.name else "5")]
J += [(flac, f) for f in sorted((N / "ne").glob("*.flac"))] + [(vol, f) for f in sorted((N / "volanti").glob("*.wav"))]
b = next((N / "itu/x").glob("*/groups.json")); g = json.load(open(b, encoding="utf-8")); print({k: (type(v).__name__, (list(v.items()) if isinstance(v, dict) else v)[:2] if isinstance(v, (dict, list)) else v) for k, v in g.items()})
at = b.parent / "audio"; dr = sorted((at / "drone").glob("*.wav")); c = 0
for iv in g["intervals"]: J.append((itu, ("drone", iv["group_id"], dr[c:c + iv["n_segments"]]))); c += iv["n_segments"]
print("drone segments used", c, "of", len(dr)); bk = sorted((at / "background").glob("*.wav")); J += [(itu, ("background", i // 50, bk[i:i + 50])) for i in range(0, len(bk), 50)]
with ThreadPoolExecutor(10) as ex: r = list(ex.map(lambda j: j[0](j[1]), [j for j in J if not (j[0] is flac and (O / ("ny__" + j[1].stem.strip("_") + ".npy")).exists())]))
s = {}
for n, d in r: k = "__".join(n.split("__")[:2]) if not n.startswith("ny") else "ny"; s.setdefault(k, []).append(d)
for k, v in s.items(): print(k, len(v), "files", round(sum(v) / 60, 1), "min")
