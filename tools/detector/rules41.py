"""Do rules on top of the net's score cut false alarms, compared at the SAME false-alarm rate?  Needs stream41.py's score streams.
   python -I -B rules41.py <tw-audio> <seed 0-3>        (run the four seeds side by side: each covers two places its nets never heard)
Rules are tuned by looking at seeds 0 and 2 only; seeds 1 and 3 are the check.

  plain        score over the line
  jump W q d   score over the line AND at least d above the q-quantile of the last W seconds (newest 15 s left out), so a hum that stays is ignored
  hold M       after an alarm, quiet until the sound has been under the line for M minutes
  slow         the net run once a second instead of twice (half the processor time)
  pair         two posts must both be over the line within 10 s; false alarms from two different recordings of the same place

Hearing is the share of a clip's scores that would alarm, averaged over every moment of background it could have arrived in.
Limits: the clip's own score is used as recorded, not mixed into the background; "pair" can't see a sound that reaches both posts at once
(a plane, a gust), and its hearing figure is the square of one post's, as if the two heard independently."""
import sys, json, time
import numpy as np
from pathlib import Path
T = Path(sys.argv[1]); SEED = int(sys.argv[2]); t0 = time.time(); RATES = (1., .2, .1); B = 10
CLIP = {"close": lambda n: n.startswith("fiber__sure") and "far" not in n and "distant" not in n, "leaving": lambda n: "distant" in n, "likely": lambda n: n.startswith("fiber__likely"), "racers": lambda n: n.startswith("field__race"), "ten-inch": lambda n: n.startswith("rawfeb10")}


def calls(flag, merge=120):
    k = np.flatnonzero(flag); return 0 if not len(k) else 1 + int((np.diff(k) > merge).sum())


def history(s, W, q):
    """q-quantile of the scores in the last W seconds, leaving out the newest 15 s; one value per 5 s, spread back to every score. No history: -99."""
    n = -(-len(s) // B); b = np.pad(s, (0, n * B - len(s)), mode="edge").reshape(n, B).max(1); w = W // 5; pad = np.r_[np.full(w + 3, np.nan), b]
    v = np.lib.stride_tricks.sliding_window_view(pad, w)[:n]; ok = np.isfinite(v).sum(1) >= 6; h = np.full(n, -99.)
    if ok.any(): h[ok] = np.nanquantile(v[ok], q, axis=1)
    return np.repeat(h, B)[:len(s)]


def solve(count, hours, cand):
    """Lowest line with at most `rate` alarms an hour, for each rate."""
    out = []
    for r in RATES:
        lo, hi = 0, len(cand) - 1
        while lo < hi:
            m = (lo + hi) // 2
            if count(cand[m]) / hours <= r: hi = m
            else: lo = m + 1
        out.append(float(cand[lo]))
    return out


rows = {}
for f in sorted((T / "cache").glob(f"stream41_wide_*_{SEED}.npz")):
    z = np.load(f); bg = {k: z[k] for k in z.files if not k.startswith(("fiber__", "field__", "elec__", "rawfeb10", "__"))}; road = [z[k] for k in z.files if k.startswith("elec__")]
    S = list(bg.values()); H = sum(map(len, S)) / 7200; al = np.concatenate(S); cand = np.quantile(al, 1 - np.geomspace(.1, 1e-6, 300)); cand[-1] = al.max() + 1e-3
    cl = {g: np.concatenate([z[k] for k in z.files if w(k)] or [np.zeros(0)]) for g, w in CLIP.items()}
    def hear(line, extra=None, share=1.):
        """extra: the moving part of the line at every background moment"""
        if extra is None: return {g: float(np.mean(v > line)) * share for g, v in cl.items() if len(v)}
        th = np.sort(np.maximum(line, extra)); return {g: float(np.mean(np.searchsorted(th, v, side="left") / len(th))) for g, v in cl.items() if len(v)}
    def put(rule, lines, res, sirens): rows.setdefault(rule, []).append({"net": f.stem[9:], "hours": H, "lines": lines, "hear": res, "sirens": sirens})
    L = solve(lambda t: sum(calls(s > t) for s in S), H, cand); put("plain", L, [hear(t) for t in L], [sum(calls(s > t) for s in road) for t in L])
    for W in (60, 180, 600):
        for q in (.5, .9):
            hs = [history(s, W, q) for s in S]; hr = [history(s, W, q) for s in road]; ha = np.concatenate(hs)[::B]
            for d in (0., 1., 2.):
                L = solve(lambda t: sum(calls((s > t) & (s > h + d)) for s, h in zip(S, hs)), H, cand); put(f"jump {W} {q} {d:g}", L, [hear(t, ha + d) for t in L], [sum(calls((s > t) & (s > h + d)) for s, h in zip(road, hr)) for t in L])
    for M in (5, 15):
        L = solve(lambda t: sum(calls(s > t, M * 120) for s in S), H, cand); R = []
        for t in L:
            muted = 0
            for s in S:
                k = np.flatnonzero(s > t)
                if len(k): m = np.zeros(len(s) + M * 120 + 1); np.add.at(m, k + 1, 1); np.add.at(m, np.minimum(k + 1 + M * 120, len(m) - 1), -1); muted += int((np.cumsum(m)[:len(s)] > 0).sum())
            R.append(hear(t, share=1 - muted / len(al)))
        put(f"hold {M}", L, R, [sum(calls(s > t, M * 120) for s in road) for t in L])
    S2 = [s[::2] for s in S]; L = solve(lambda t: sum(calls(s > t, 60) for s in S2), H, cand); put("slow", L, [hear(t) for t in L], [sum(calls(s[::2] > t, 60) for s in road) for t in L])
    rng = np.random.default_rng(0); by = {}
    for k, s in bg.items(): by.setdefault(k.split("__")[0], []).append(s)
    P = [];
    for v in by.values():
        o = rng.permutation(len(v))
        for a, b in zip(o, np.roll(o, 1)):
            if a != b: m = min(len(v[a]), len(v[b])); P.append((v[a][:m], v[b][:m]))
    near = lambda x: np.convolve(x, np.ones(41))[20:20 + len(x)] > 0
    HP = sum(len(a) for a, _ in P) / 7200; L = solve(lambda t: sum(calls((a > t) & near(b > t)) for a, b in P), HP, cand); put("pair", L, [{g: v * v for g, v in hear(t).items()} for t in L], [0, 0, 0])
json.dump(rows, open(T / "cache" / f"rules41_{SEED}.json", "w")); print(f"seed {SEED}: {len(rows['plain'])} nets, {rows['plain'][0]['hours']:.0f} h, {time.time() - t0:.0f} s")
