"""Cache test flights of the real target: a heavy 10-13 inch FPV flown past a post at 37 mph, 100 ft up, clean, at 1 m = 0 dBA.
   python -I -B passes37.py <tripwire/tools/sensormodel> <tw-audio>   ->  cache/fly<37|60>_<build>.npy  [piece, distance, sample]
The same pieces are also flown at 60 mph, so the two speeds can be compared fairly. Both flights cover the same stretch of ground.
  fiber   the confirmed fiber FPV (DVIDS 994341, climb-out and close pass)      fiber2  the likely one (994481)
  ten     a ten-inch FPV (Feb 10), its clearest 6 s stretches                   big72 / big73  a 7-inch FPV slowed to ten-inch pitch
Limits: the camera's own wind noise and automatic gain are in the fiber pieces; no ground effect, trees or Doppler."""
import os, sys, numpy as np
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ.setdefault(k, "1")
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), sys.argv[1] if len(sys.argv) > 1 else "."]
import range_sim as RS
from range_sim import raw, dba, ProcessPoolExecutor
DIST = (0, 150, 300, 500, 800); FS = 16000; SPEED = {"37": (16.54, 40), "60": (26.8, 24)}


def clear(x, n):
    """The n clearest 6 s stretches: strongest steady lines above the local average, 125-4,100 Hz."""
    W = 6 * FS; o = []
    for i in range(0, len(x) - W + 1, W):
        q = x[i:i + W]; S = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(q, 1024)[::512] * np.hanning(1024), axis=1))[:, 8:264] ** 2; L = 10 * np.log10(S.mean(0) + 1e-12); L = L - np.convolve(np.pad(L, 16, mode="edge"), np.ones(33) / 33, "valid"); o.append((np.sort(L)[-8:].mean(), i))
    return [x[i:i + W] for _, i in sorted(o, reverse=True)[:n]]


def fly(a):
    q, sp = a; RS.V, RS.SEC = SPEED[sp]; q = q / 10 ** (dba(q + 1e-6) / 20); return np.stack([RS.flyby(q, d) for d in DIST]).astype(np.float32)


if __name__ == "__main__":
    T = Path(sys.argv[2]); C = T / "cache"; C.mkdir(exist_ok=True); N = lambda *k: [T / "npy4" / f"fiber__{q}.npy" for q in k]; big = lambda x: np.interp(np.arange(0, len(x) - 1, .75), np.arange(len(x)), x)
    six = lambda x: np.resize(x, 6 * FS); S = {"fiber": [six(raw(p)) for p in N("sure-994341__drone__climbout", "sure-994341__drone__closepass")], "fiber2": [six(raw(p)[:6 * FS]) for p in N("likely-994481__drone__departure", "likely-994481__drone__return")]}
    ten = sum((clear(raw(p), 2) for p in sorted((T / "npy3").glob("rawfeb10__*low*.npy")) if len(np.load(p, mmap_mode="r")) >= 6 * FS), []); S["ten"] = ten[:14]
    for k, s in (("big72", "__fpv_72"), ("big73", "__fpv_73")): S[k] = sum((clear(big(raw(p)), 2) for p in sorted((T / "npy").glob(f"*{s}*.npy"))), [])[:10]
    with ProcessPoolExecutor(10) as ex:
        F = {(k, sp): ex.map(fly, [(q, sp) for q in v]) for k, v in S.items() for sp in SPEED}
        for (k, sp), v in F.items(): x = np.stack(list(v)); np.save(C / f"fly{sp}_{k}.npy", x); print(sp, k, x.shape, flush=True)
