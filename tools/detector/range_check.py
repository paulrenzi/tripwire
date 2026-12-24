"""Does the big gain from hearing the right kind of drone survive when the test drone is a different airframe?
   python -I -B range_check.py <tripwire/tools/sensormodel> <npy folder>      (about a minute)
"""
import os, sys, numpy as np
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ.setdefault(k, "2")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import range_sim as R
from range_sim import fit, hold, job, ProcessPoolExecutor
import real_audio
R.LEADS, R.DIST = (40, 50, 60), (0, 150, 300, 450, 600, 800); R.batear = lambda y: None


def case(a):
    name, P, Nn, Q, n0, nt, qt, te = a; X = np.concatenate([P, Nn, Q]); y = np.r_[np.ones(len(P)), np.zeros(len(Nn) + len(Q))]
    w = np.r_[np.full(len(P), .5 / len(P)), np.full(len(Nn), .35 / len(Nn)), np.full(len(Q), .15 / len(Q))]
    nets = [fit(X, y, w, seed=s) for s in range(3)]; net = lambda M: np.mean([n(M) for n in nets], 0)
    s0 = np.sort([hold(net(m)) for m in n0])[::-1]; sn = np.array([hold(net(m)) for m in nt]); sq = np.array([hold(net(m)) for m in qt]); sp = [(d, l, hold(net(m))) for d, l, m, _ in te]
    out = f"\n{name}  ({len(te) // len(R.DIST) // len(R.LEADS)} passes a cell, {len(qt) * 6 / 60:.0f} min of plain outdoors)"
    for frac in (.005, .001):
        t = s0[int(frac * len(s0))]; out += f"\n  line at {frac:.1%}: other sounds {np.mean(sn > t):.1%}, plain outdoors {int((sq > t).sum())} alarms"
        for L in R.LEADS:
            g = np.array([np.mean([s > t for d, l, s in sp if d == dd and l == L]) for dd in R.DIST]); f = lambda d: np.interp(d, R.DIST, g, right=0.); row = []
            for S in (300, 500, 700, 1000):
                x = np.linspace(0, S / 2, 41); a, b = f(x), f(S - x); row.append(f"{np.mean(1 - (1 - a) * (1 - b)):4.0%}/{np.mean(a * b):4.0%}")
            out += f"\n    lead {L}: " + " ".join(f"{d}ft {v:.0%}" for d, v in zip(R.DIST, g)) + "   | either/both posts at 300, 500, 700, 1000 ft: " + "  ".join(row)
    return out


if __name__ == "__main__":
    D = Path(sys.argv[2]); A = sorted(D.glob("*.npy")); fold = lambda p: int(p.name.split("__")[-1][0]); has = lambda *k: [p for p in A if any(q in p.name for q in k)]
    esc = [p for p in A if p.name.startswith("esc")]; bg = has("ambient", "wind_1", "car_1"); mach = has("trimmer", "leafblower"); btr, bte = bg[::2], bg[1::2]
    f5, a72, a73 = has("__fpv5"), has("__fpv_72"), has("__fpv_73"); etr, ete = [p for p in esc if fold(p) <= 3], [p for p in esc if fold(p) > 3]; allf = f5 + a72 + a73
    with ProcessPoolExecutor(8) as ex:
        n0 = ex.map(job, [(p, btr, (0, 15), 500 + i, False, 14) for i, p in enumerate(etr + mach[::2])], chunksize=12); q0 = ex.map(job, [(p, btr, None, 1, False, 0) for p in btr])
        nt = ex.map(job, [(p, bte, (0, 10, 20), 7000 + i, False, 14) for i, p in enumerate(ete + mach[1::2])], chunksize=12); qt = ex.map(job, [(p, bte, None, 2, False, 0) for p in bte])
        pt = {p: ex.submit(job, (p, btr, (-6, 0, 6, 15), i, False, 14)) for i, p in enumerate(allf)}; ps = {p: ex.submit(R.pjob, (p, bte, 40 + i, 6)) for i, p in enumerate(allf)}
        n0, q0, nt, qt = [[w for _, o in r for _, w, _ in o] for r in (n0, q0, nt, qt)]; pt = {k: [w for _, w, _ in v.result()[1]] for k, v in pt.items()}; ps = {k: v.result() for k, v in ps.items()}
        Nn, Q = np.concatenate(n0), np.concatenate(q0)
        C = {"A  trained on 5 in + drone 72, tested on drone 73": (f5 + a72, a73), "B  trained on 5 in + drone 73, tested on drone 72": (f5 + a73, a72),
             "C  trained on 5 in only, tested on both 7 in": (f5, a72 + a73), "D  same drones, other recordings": (allf[::2], allf[1::2])}
        for o in ex.map(case, [(k, np.concatenate([w for p in tr for w in pt[p]]), Nn, Q, n0 + q0, nt, qt, [r for p in te for r in ps[p]]) for k, (tr, te) in C.items()]): print(o, flush=True)
