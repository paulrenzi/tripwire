"""NY hours -> npy2/ny__*.npy, plus three one-minute excerpts each for laying drones over.  prep3.py <tw-audio>"""
import sys, subprocess, numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R = Path(sys.argv[1]); O = R / "npy2"
def go(f):
    k = f.stem.strip("_"); n = O / f"ny__{k}.npy"
    if n.exists(): return k, "have"
    p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True); x = np.frombuffer(p.stdout, np.float32); x = x / max(np.percentile(np.abs(x), 99.99) * 2, 1e-9)
    x = (np.clip(x, -1, 1) * 32767).astype(np.int16); np.save(O / f"ny__{k}.new.npy", x); (O / f"ny__{k}.new.npy").replace(n)
    for m in (8, 27, 46):
        q = x[m * 60 * 16000:(m + 1) * 60 * 16000]
        if len(q) > 16000: np.save(O / f"nybg__{k}__{m}.npy", (q * (16000. / max(np.abs(q.astype(float)).max(), 1))).astype(np.int16))
    return k, round(len(x) / 16000 / 60, 1)
with ThreadPoolExecutor(4) as ex: print(*ex.map(go, sorted((R / "new/ne").glob("*.flac"))), sep="\n")
