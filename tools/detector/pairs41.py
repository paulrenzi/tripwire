"""What does it buy to make two neighbouring posts agree?  Needs raw41.py's score streams (two raw scores a second).
   python -I -B pairs41.py <tw-audio> <seed 0-3>        (run the four seeds side by side)
False alarms: each recording is laid beside up to 24 others from the same place, so 30-40 h of sound make several hundred pair-hours.
That is enough to set a line for one false alarm a WEEK, which one post alone can't be tested at.
It assumes two posts are fooled at different moments. Seed 3 checks that on the Amazon recordings, where 3 or 4 recorders ran at the same time.
Hearing is given twice: "same" if both posts hear the drone equally well at the same moments, "square" if they hear it independently."""
import sys, json, time
import numpy as np
from pathlib import Path
T = Path(sys.argv[1]); SEED = int(sys.argv[2]); t0 = time.time(); WEEK = 1 / 168
CLIP = {"close": lambda n: n.startswith("fiber__sure") and "far" not in n and "distant" not in n, "leaving": lambda n: "distant" in n, "likely": lambda n: n.startswith("fiber__likely"), "racers": lambda n: n.startswith("field__race"), "ten-inch": lambda n: n.startswith("rawfeb10")}


def calls(flag, merge):
    k = np.flatnonzero(flag); return 0 if not len(k) else 1 + int((np.diff(k) > merge).sum())


def avg(x, n): return np.convolve(x, np.ones(n) / n, "valid") if len(x) >= n else np.full(1, x.mean())


def near(f, n): return np.convolve(f, np.ones(2 * n + 1))[n:n + len(f)] > 0


def lowest(count, hours, rate, cand):
    lo, hi = 0, len(cand) - 1
    while lo < hi:
        m = (lo + hi) // 2
        if count(cand[m]) / hours <= rate: hi = m
        else: lo = m + 1
    return float(cand[lo]), count(cand[lo])


out = []
for f in sorted((T / "cache").glob(f"raw41_wide_*_{SEED}.npz")):
    z = np.load(f); r = {"net": f.stem[6:]}
    for mode, step, n in (("twice a second", 1, 5), ("once a second", 2, 3)):          # both average about 4 s of sound
        per = 7200 // step; mg = 120 // step; nb = 20 // step; s = {k: avg(z[k][::step], n) for k in z.files if not k.startswith("__")}
        bg = {k: v for k, v in s.items() if not k.startswith(("fiber__", "field__", "elec__", "rawfeb10"))}; S = list(bg.values()); H = sum(map(len, S)) / per
        al = np.concatenate(S); cand = np.quantile(al, 1 - np.geomspace(.3, 1e-6, 400)); cand[-1] = al.max() + 1e-3; by = {}
        for k, v in bg.items(): by.setdefault(k.split("__")[0], []).append(v)
        P = [(a, (a + d) % len(v), v) for v in by.values() for d in range(1, min(len(v), 25)) for a in range(len(v))]; HP = sum(min(len(v[a]), len(v[b])) for a, b, v in P) / per
        def joint(t):
            c = 0
            for v in by.values():
                fl = [x > t for x in v]; hot = [k for k, x in enumerate(fl) if x.any()]; nr = {k: near(fl[k], nb) for k in hot}; hs = set(hot)
                for d in range(1, min(len(v), 25)):
                    for a in hot:
                        b = (a + d) % len(v)
                        if b in hs: m = min(len(fl[a]), len(fl[b])); c += calls(fl[a][:m] & nr[b][:m], mg)
            return c
        hear = lambda t: {g: float(np.mean(np.concatenate(v) > t)) for g, w in CLIP.items() if (v := [x for k, x in s.items() if w(k)])}
        o = {"hours": H, "pair hours": HP}
        for name, rate in (("0.2/h", .2), ("1/h", 1.)): t, c = lowest(lambda t: sum(calls(x > t, mg) for x in S), H, rate, cand); o[f"one post, {name}"] = {"line": t, "alarms": c, "hear": hear(t)}
        for name, rate in (("0.2/h", .2), ("1 a day", 1 / 24), ("1 a week", WEEK)): t, c = lowest(joint, HP, rate, cand); o[f"two posts, {name}"] = {"line": t, "alarms": c, "hear": hear(t), "each post alone": sum(calls(x > t, mg) for x in S) / H}
        if SEED == 3:
            tm = lambda k: k.rsplit("_2019", 1)[1]; am = [k for k in bg if k.startswith("amazon")]; res = {}
            for t in (o["one post, 1/h"]["line"], o["two posts, 1 a week"]["line"], o["two posts, 0.2/h"]["line"]):
                real = [0, 0.]; other = [0, 0.]
                for a in am:
                    for b in am:
                        if a != b: m = min(len(bg[a]), len(bg[b])); q = real if tm(a) == tm(b) else other; q[0] += calls((bg[a][:m] > t) & near(bg[b][:m] > t, nb), mg); q[1] += m / per
                res[f"{t:.2f}"] = {"alone": sum(calls(bg[k] > t, mg) for k in am), "same time": real, "different time": other}
            o["amazon"] = res
        r[mode] = o
    out.append(r)
json.dump(out, open(T / "cache" / f"pairs41_{SEED}.json", "w"), indent=1); print(f"seed {SEED}: {len(out)} nets, {time.time() - t0:.0f} s")
