"""How far apart can the posts be? Real FPV recordings flown past a post in the model, scored by the small net.

A straight pass at 60 mph and 100 ft up. The drone fades with distance (spreading plus air absorption, ISO 9613-1, 59 F,
70% humidity). No ground effect, trees or Doppler. What matters is `lead` = the drone's dBA at 3.3 ft minus the background dBA.
   python -I -B range_sim.py <tripwire/tools/sensormodel> <npy folder>
"""
import sys, csv, numpy as np
from pathlib import Path
sys.path.insert(0, sys.argv[1] if __name__ == "__main__" else sys.path[0])
SM = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if SM: sys.path.insert(0, str(SM))
from concurrent.futures import ProcessPoolExecutor
from real_audio import windows, raw, pieces, fit, hold, job, dba, FS, batear

V, H, FT, SEC = 26.8, 30.5, 0.3048, 24
LEADS = (30, 35, 40, 45, 50, 55, 60)
DIST = (0, 50, 100, 150, 200, 300, 400, 500, 650, 800, 1000)            # closest ground distance, ft


def absorb(f, T=288.15, rh=70.):
    """ISO 9613-1 air absorption, dB per metre."""
    T0, T01 = 293.15, 273.16; h = rh * 10 ** (-6.8346 * (T01 / T) ** 1.261 + 4.6151); f = np.maximum(f, 1.)
    frO = 24 + 4.04e4 * h * (.02 + h) / (.391 + h); frN = (T / T0) ** -.5 * (9 + 280 * h * np.exp(-4.17 * ((T / T0) ** (-1 / 3) - 1)))
    return 8.686 * f ** 2 * (1.84e-11 * (T / T0) ** .5 + (T / T0) ** -2.5 * (.01275 * np.exp(-2239.1 / T) / (frO + f ** 2 / frO) + .1068 * np.exp(-3352 / T) / (frN + f ** 2 / frN)))


NF, HP = 1024, 512; WIN = np.sqrt(.5 * (1 - np.cos(2 * np.pi * np.arange(NF) / NF))); ALPHA = absorb(np.fft.rfftfreq(NF, 1 / FS))


def flyby(q, d_ft):
    """q is the drone at 1 m, one steady piece. Loop it and fade it along the pass."""
    x = np.resize(q, SEC * FS + NF); fr = np.lib.stride_tricks.sliding_window_view(x, NF)[::HP]; t = np.arange(len(fr)) * HP / FS - SEC / 2
    r = np.sqrt((V * t) ** 2 + (d_ft * FT) ** 2 + H ** 2)[:, None]
    S = np.fft.rfft(fr * WIN, axis=1) * 10 ** (-(ALPHA[None] * r) / 20) / r; y = np.zeros(len(x)); fr = np.fft.irfft(S, NF, axis=1) * WIN
    for i, f in enumerate(fr): y[i * HP:i * HP + NF] += f
    return y[:SEC * FS]


def pjob(a):
    p, bg, seed, cap = a; rng = np.random.default_rng(seed); B = [raw(b) for b in bg]; out = []
    P = pieces(raw(p)); P = [P[i] for i in rng.permutation(len(P))[:cap]]
    for q in P:
        q = q / 10 ** (dba(q + 1e-6) / 20)
        for d in DIST:
            y0 = flyby(q, d)
            for L in LEADS:
                b = B[rng.integers(len(B))]; n = SEC * FS; b = np.resize(b, max(n, len(b))); i = rng.integers(0, len(b) - n + 1); b = b[i:i + n]
                b = b / 10 ** (dba(b + 1e-6) / 20); y = b + y0 * 10 ** (L / 20); y = y / np.abs(y).max() * .5
                out.append((d, L, windows(y), batear(y) is not None))
    return out


if __name__ == "__main__":
    D = Path(sys.argv[2]); A = sorted(D.glob("*.npy")); fold = lambda p: int(p.name.split("__")[-1][0]); has = lambda *k: [p for p in A if any(q in p.name for q in k)]
    esc = [p for p in A if p.name.startswith("esc")]; bg = has("ambient", "wind_1", "car_1"); mach = has("trimmer", "leafblower"); btr, bte = bg[::2], bg[1::2]
    f5, f7 = has("__fpv5"), has("__fpv7"); etr, ete = [p for p in esc if fold(p) <= 3], [p for p in esc if fold(p) > 3]
    CASE = {"never heard this size (5 in > 7 in)": (f5, f7), "never heard this size (7 in > 5 in)": (f7, f5), "has heard both sizes": (f5[::2] + f7[::2], f5[1::2] + f7[1::2])}
    with ProcessPoolExecutor(12) as ex:
        n0 = ex.map(job, [(p, btr, (0, 15), 500 + i, False, 14) for i, p in enumerate(etr + mach[::2])], chunksize=12); q0 = ex.map(job, [(p, btr, None, 1, False, 0) for p in btr])
        nt = ex.map(job, [(p, bte, (0, 10, 20), 7000 + i, False, 14) for i, p in enumerate(ete + mach[1::2])], chunksize=12); qt = ex.map(job, [(p, bte, None, 2, False, 0) for p in bte])
        pt = {p: ex.submit(job, (p, btr, (-6, 0, 6, 15), i, False, 14)) for i, p in enumerate(f5 + f7)}; ps = {p: ex.submit(pjob, (p, bte, 40 + i, 6)) for i, p in enumerate(f5 + f7)}
        n0, q0, nt, qt = [[w for _, o in r for _, w, _ in o] for r in (n0, q0, nt, qt)]; pt = {k: [w for _, w, _ in v.result()[1]] for k, v in pt.items()}; ps = {k: v.result() for k, v in ps.items()}
    Nn, Q = np.concatenate(n0), np.concatenate(q0); T = {}
    def table(name, G):
        print(f"\n{name}\n   lead dB |" + "".join(f"{d:6d}" for d in DIST) + " ft    spacing for 90% / 80%, one post / any of its neighbours too")
        for j, L in enumerate(LEADS):
            g = lambda d: np.interp(d, DIST, G[j], right=0.); out = []
            for goal in (.9, .8):
                for multi in (0, 1):
                    best = 0
                    for S in range(50, 2001, 25):
                        x = np.linspace(0, S / 2, 41); miss = 1 - g(x)
                        if multi: miss = miss * (1 - g(S - x)) * (1 - g(S + x)) * (1 - g(2 * S - x))
                        if (1 - miss).mean() >= goal: best = S
                    out.append(best)
            print(f"   {L:7d} |" + "".join(f"{v:6.0%}" for v in G[j]) + f"        {out[0]:5d} {out[1]:5d}  / {out[2]:5d} {out[3]:5d}")
    allp = [r for v in ps.values() for r in v]
    table("TODAY'S FIRMWARE", [[np.mean([s for d, l, w, s in allp if d == dd and l == L]) for dd in DIST] for L in LEADS])
    for name, (tr, te) in CASE.items():
        P = np.concatenate([w for p in tr for w in pt[p]]); X = np.concatenate([P, Nn, Q]); y = np.r_[np.ones(len(P)), np.zeros(len(Nn) + len(Q))]
        w = np.r_[np.full(len(P), .5 / len(P)), np.full(len(Nn), .35 / len(Nn)), np.full(len(Q), .15 / len(Q))]
        for hid in (12, 32):
            nets = [fit(X, y, w, hidden=hid, seed=s) for s in range(3)]; net = lambda M: np.mean([n(M) for n in nets], 0)
            a = np.sort([hold(net(m)) for m in n0 + q0])[::-1]; thr = a[int(.005 * len(a))]; te_r = [r for p in te for r in ps[p]]
            fa = np.mean([hold(net(m)) > thr for m in nt]); fq = sum(hold(net(m)) > thr for m in qt) / (len(qt) * 6 / 3600); sc = [(d, l, hold(net(m)) > thr) for d, l, m, _ in te_r]
            table(f"SMALL NET, {hid} wide, {name}: other sounds set it off {fa:.1%}, plain outdoors {fq:.1f} an hour, {len(te_r)//len(DIST)//len(LEADS)} passes a cell", [[np.mean([s for d, l, s in sc if d == dd and l == L]) for dd in DIST] for L in LEADS])
