"""Flights with measured distance (Fraunhofer), both recipes at the same false-alarm rate, over four day splits.
Lines come from `fair41.py pairs 40 fraun`.  The drones here are camera drones, held out of every run."""
import sys, json
import numpy as np
src = open("C:/Users/paulm/tw-audio/step1/fair41.py", encoding="utf-8").read().split('if MODE == "preview"')[0]; sys.argv = ["fair41.py", "x", "40"]; exec(src)
G = json.load(open(T / "runs41/pairsfraun.txt.json")); BINS = ((0, 100), (100, 200), (200, 300), (300, 500), (500, 800)); SEEDS = (0, 1, 2, 3); D = {}
C = []
for f in sorted((T / "npy4").glob("fraun__*.npy")):
    if f.name.endswith(".dist.npy") or not any(k in f.name for k in ("Phantom4", "Mavic", "Align")): continue
    C.append((np.load(f), np.load(f.with_name(f.stem + ".dist.npy"))))
for s in SEEDS:
    P = [load(f"wide_fraun_{s}", "runs41"), load(f"new_fraun_{s}", "runs40")]; O = [[o for o in G[k] if o["name"] == f"{k}_fraun_{s}"][0] for k in ("wide", "new")]; Q, R_ = [], []
    for x, d in C: q = scores([n for n, _ in P], x); Q.append(q); R_.append(np.interp(np.arange(q.shape[1]) * .5 + 2., np.arange(len(d)) * .5, d))
    q, r = np.concatenate(Q, 1), np.concatenate(R_)
    for key in ("own", "0.2", "1.0", "1 merged"):
        for k, a in enumerate(("wide", "new")):
            t = P[k][1]["lines"]["strict"] if key == "own" else O[k][key]["line"]
            D.setdefault((key, a), []).append([float(np.mean(q[k][(r >= x) & (r < y)] > t)) for x, y in BINS])
print("seconds in each band:", [int(((r >= x) & (r < y)).sum() // 2) for x, y in BINS], BINS)
for (key, a), v in D.items(): v = np.array(v); print(f"{key:9s} {a:5s} mean " + " ".join(f"{m:4.0%}" for m in v.mean(0)) + "    by split " + " | ".join(" ".join(f"{m:.0%}" for m in w) for w in v))
json.dump({f"{k[0]} {k[1]}": v for k, v in D.items()}, open(T / "runs_dist" / "distance.json", "w"), indent=1)
