"""Do more drone recordings help the small net catch an FPV build it has never heard?

Six FPV builds. Each one is held out in turn. The net is trained on (a) only the other Saarmets drones, as before, or
(b) every other drone we now have. The alarm line is set on training sound only, then false alarms are counted on hours of
real outdoor sound from other days. Also scored on two sets recorded at real distances: ITU (outdoors, to about 1.2 mi)
and Lund (positions measured).
   python -I -B fpv_check.py <tripwire/tools/sensormodel> <tw-audio folder>
"""
import os, sys, numpy as np
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ.setdefault(k, "2")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import range_sim as R
from range_sim import fit, hold, job, windows, FS, ProcessPoolExecutor
R.LEADS, R.DIST = (30, 35, 40, 50), (0, 150, 300, 500); R.batear = lambda y: None
C6 = 6 * FS


def chunks(a):
    """Every 6 s of a long recording, as features."""
    p, i, j = a; x = np.load(p, mmap_mode="r")[i:j].astype(np.float32) / 32768.
    return np.stack([windows(x[k:k + C6] + 1e-5).astype(np.float32) for k in range(0, len(x) - C6 + 1, C6)])


def case(a):
    name, pos, neg, lineset, tests, nte, nyte, itd, itb, lund = a; rng = np.random.default_rng(1)
    X = [m for m, _ in pos] + [m for m, _ in neg]; y = np.concatenate([np.ones(sum(len(m) for m, _ in pos)), np.zeros(sum(len(m) for m, _ in neg))])
    w = np.concatenate([np.full(len(m), s / len(m)) for m, s in pos + neg]); X = np.concatenate(X)
    nets = [fit(X, y, w, seed=s) for s in range(3)]; net = lambda M: np.mean([n(M) for n in nets], 0); H = lambda ms: np.array([hold(net(m)) for m in ms])
    L0 = np.sort(H(lineset))[::-1]; sny, sn, sd, sb = H(nyte), H(nte), {k: H(v) for k, v in itd.items()}, H(itb); st = [(d, l, hold(net(m))) for d, l, m, _ in tests]; sl = [(d, h) for d, h in zip(lund[0], H(lund[1]))]; out = {}
    for lab, fr in (("strict", .0005), ("loose", .002)):
        t = L0[int(fr * len(L0))]
        out[lab] = dict(ny=(int((sny > t).sum()), len(sny) * 6 / 3600), other=np.mean(sn > t), grid={(d, l): np.mean([s > t for a_, b_, s in st if a_ == d and b_ == l]) for d in R.DIST for l in R.LEADS}, n=len(st) // 16,
                        itu=(sum((v > t).any() for v in sd.values()), len(sd), np.mean(np.concatenate(list(sd.values())) > t), np.mean(sb > t)),
                        lund=[(a_, b_, np.mean([h > t for d, h in sl if a_ <= d < b_]), sum(a_ <= d < b_ for d, _ in sl)) for a_, b_ in ((0, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 5000))])
    return name, out


if __name__ == "__main__":
    T = Path(sys.argv[2]); A = sorted((T / "npy").glob("*.npy")); B = sorted((T / "npy2").glob("*.npy")); has = lambda *k: [p for p in A + B if any(q in p.name for q in k)]
    fold = lambda p: int(p.name.split("__")[-1][0]); esc = [p for p in A if p.name.startswith("esc")]; etr, ete = [p for p in esc if fold(p) <= 3], [p for p in esc if fold(p) > 3]
    mach = has("trimmer", "leafblower"); fw = has("fireworks"); ny = has("ny__"); nbg = has("nybg__"); bg = has("ambient__rural", "wind_1", "car_1", "Wind_recording")
    nytr, nyte = ny[::2], ny[1::2]; day = lambda p: p.name.split("__")[1][:7]; btr = bg[::2] + [p for p in nbg if day(p) in {day(q) for q in nytr}]; bte = bg[1::2] + [p for p in nbg if day(p) in {day(q) for q in nyte}]
    FPV = {"5 in (Saarmets)": has("__fpv5"), "7 in, drone 72": has("__fpv_72"), "7 in, drone 73": has("__fpv_73"), "4 in (Batear)": has("4inch"), "5 in (Batear)": has("5inch"), "DJI FPV (Salford)": has("djifpv")}
    OTH = {"mavic": has("mavic-pro"), "mini4": has("mini-4-pro"), "mini3": has("mini3pro"), "m300": has("m300"), "typhoon": has("typhoon")}
    for k, v in {**FPV, **OTH}.items(): print(f"{k:20s}{len(v):3d} files {sum(len(np.load(p, mmap_mode='r')) for p in v) / FS / 60:6.1f} min")
    print(f"outdoor hours: train {len(nytr)}, test {len(nyte)}", flush=True); lun = [p for p in (T / "new/lund").glob("lund__*.npy")]
    cut = lambda ps: [(p, i, i + 600 * FS) for p in ps for i in range(0, len(np.load(p, mmap_mode="r")) - C6, 600 * FS)]
    with ProcessPoolExecutor(12) as ex:
        ntr = ex.map(job, [(p, btr, (0, 15), 500 + i, False, 14) for i, p in enumerate(etr + mach[::2] + fw[::2])], chunksize=12); nte = ex.map(job, [(p, bte, (0, 10, 20), 7000 + i, False, 14) for i, p in enumerate(ete + mach[1::2] + fw[1::2])], chunksize=12)
        a, b = ex.map(chunks, cut(nytr)), ex.map(chunks, cut(nyte)); itd = {p.name: ex.submit(chunks, (p, 0, None)) for p in has("itu__drone") if len(np.load(p, mmap_mode="r")) >= C6}; itb = ex.map(chunks, [(p, 0, None) for p in has("itu__background")])
        pt = {k: ex.map(job, [(p, btr, (-6, 0, 6, 15), i, False, 8) for i, p in enumerate(v)]) for k, v in {**FPV, **OTH}.items()}; ps = {k: [ex.submit(R.pjob, (p, bte, 40 + i, max(2, 36 // max(len(v), 1) + 1))) for i, p in enumerate(v)] for k, v in FPV.items()}; lu = {p: ex.submit(chunks, (p, 0, None)) for p in lun}
        flat = lambda r: [w for _, o in r for _, w, _ in o]; ntr, nte = flat(ntr), flat(nte); nyA, nyB = np.concatenate(list(a)), np.concatenate(list(b)); pt = {k: np.concatenate(flat(v)) for k, v in pt.items()}
        ps = {k: [r for f in v for r in f.result()] for k, v in ps.items()}; itd = {k: v.result() for k, v in itd.items()}; itb = np.concatenate(list(itb)); ld, lm = [], []
        for p, f in lu.items():
            g = np.genfromtxt(T / "new/lund" / (p.stem[6:] + "__ground_truth.csv"), delimiter=",", skip_header=1, usecols=(1, 2, 3, 4)); M = f.result()
            for i, m in enumerate(M):
                k = (g[:, 0] >= i * 6) & (g[:, 0] < i * 6 + 6)
                if k.any(): ld.append(np.linalg.norm(g[k, 1:], axis=1).mean() / .3048); lm.append(m)
        nyq = nyA[::3].reshape(-1, nyA.shape[-1]); neg = [(np.concatenate(ntr), .30), (nyq, .20)]; line = list(nyA) + ntr; J = []
        for k in FPV:
            old = [q for q in list(FPV)[:3] if q != k]; new = [q for q in FPV if q != k]
            for lab, F, O in (("before", old, []), ("now", new, list(OTH))):
                wf = .5 if not O else .35; J.append((k + "|" + lab, [(pt[q], wf / len(F)) for q in F] + [(pt[q], .15 / len(O)) for q in O], neg, line, ps[k], nte, list(nyB), itd, itb, (ld, lm)))
        J.append(("nothing held out|now", [(pt[q], .35 / 6) for q in FPV] + [(pt[q], .15 / len(OTH)) for q in OTH], neg, line, [], nte, list(nyB), itd, itb, (ld, lm)))
        res = list(ex.map(case, J))
    for lab in ("strict", "loose"):
        print(f"\n=== {lab} alarm line. Caught by one post, by closest distance (ft), at a lead of 30 / 35 / 40 / 50 dB")
        for n, o in res:
            o = o[lab]; k, v = n.split("|"); g = "" if not o["n"] else "  ".join(f"{d}ft " + "/".join(f"{o['grid'][d, l]:.0%}" for l in R.LEADS) for d in R.DIST)
            print(f"{k:20s}{v:7s} false alarms {o['ny'][0]:3d} in {o['ny'][1]:.1f} h, other sounds {o['other']:.1%} | {g} (n={o['n']}) | ITU {o['itu'][0]}/{o['itu'][1]} flights, {o['itu'][2]:.0%} of time, background {o['itu'][3]:.0%} | Lund " + " ".join(f"{a_}-{b_}ft {v_:.0%}(n{c_})" for a_, b_, v_, c_ in o["lund"]))
