"""Field recordings (Zenodo 21935566) -> 16 kHz mono int16 .npy in npy3/. Name: <session>__<device>__<kind>__<n>.npy"""
import os, re, sys, glob, subprocess, numpy as np, concurrent.futures as cf
sys.stdout.reconfigure(encoding="utf-8")
src, out = "C:/Users/paulm/tw-audio/new/field/fpv", "C:/Users/paulm/tw-audio/npy3"
os.makedirs(out, exist_ok=True)
def one(p):
    n = os.path.basename(p)
    s = "feb10" if n.startswith("labeled_data__palmahaim") else "ariel" if "ariel" in n else "may27" if "PALMAHIM27" in n else "rawfeb10"
    parts = n.split("__")
    if s == "rawfeb10":
        dev, kind, num = parts[1], "raw", re.sub(r"\W+", "_", parts[2].rsplit(".", 1)[0])
    else:
        dev = parts[2] if s != "may27" or parts[2] not in ("DJIGRAY", "DJI_BLACK") else parts[2] + "-" + parts[3][-6:]
        kind = parts[-2]; m = re.search(r"(\d+)\.wav$", n); num = m.group(1) if m else "0"
    dst = f"{out}/{s}__{re.sub(r'[^A-Za-z0-9-]+', '', dev)}__{kind}__{num}.npy"
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.int16)
    if len(x) < 8000: return "short/bad " + n + " " + r.stderr.decode("utf-8", "replace")[:80]
    if os.path.exists(dst): return "COLLIDE " + dst
    np.save(dst, x); return None
ps = [p for p in glob.glob(src + "/*") if p.endswith((".wav", ".m4a")) and "/labeled" in p.replace("\\", "/") or "Freeflight" in p]
with cf.ThreadPoolExecutor(8) as ex:
    bad = [r for r in ex.map(one, ps) if r]
print(len(ps), "in;", len(glob.glob(out + "/*.npy")), "out"); print("\n".join(bad))
import collections; t = collections.Counter()
for f in glob.glob(out + "/*.npy"):
    a = os.path.basename(f).split("__"); t[a[0], a[1], a[2]] += len(np.load(f, mmap_mode="r")) / 16000 / 60
for k in sorted(t): print(*k, round(t[k], 1), "min")
