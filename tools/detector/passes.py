"""Cache the test flights once: each FPV build flown past a post at 60 mph, 100 ft up, clean, at 1 m = 0 dBA.
   python -I -B passes.py <tripwire/tools/sensormodel> <tw-audio folder>   ->  cache/pass_<build>.npy  [piece, distance, sample]
"""
import os, sys, numpy as np
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ.setdefault(k, "1")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from range_sim import flyby, pieces, raw, dba, ProcessPoolExecutor
DIST = (0, 150, 300, 500, 800); WANT = 24
BUILD = {"saar5": "__fpv5", "saar72": "__fpv_72", "saar73": "__fpv_73", "bat4": "4inch", "bat5": "5inch", "dji": "djifpv"}


def one(a):
    p, seed, cap = a; P = pieces(raw(p)); rng = np.random.default_rng(seed); out = []
    for i in rng.permutation(len(P))[:cap]: q = P[i] / 10 ** (dba(P[i] + 1e-6) / 20); out.append(np.stack([flyby(q, d) for d in DIST]).astype(np.float32))
    return out


if __name__ == "__main__":
    T = Path(sys.argv[2]); C = T / "cache"; C.mkdir(exist_ok=True); A = sorted((T / "npy").glob("*.npy")) + sorted((T / "npy2").glob("*.npy"))
    with ProcessPoolExecutor(10) as ex:
        F = {k: [ex.submit(one, (p, 40 + i, WANT // len([q for q in A if s in q.name]) + 1)) for i, p in enumerate(q for q in A if s in q.name)] for k, s in BUILD.items()}
        for k, v in F.items(): x = np.stack([o for f in v for o in f.result()][:36]); np.save(C / f"pass_{k}.npy", x); print(k, x.shape, flush=True)
