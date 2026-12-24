"""Which recordings of the held-out places set each wide net off, at its own strict line, and at what pitch."""
import sys, collections
import numpy as np
src = open("C:/Users/paulm/tw-audio/step1/fair41.py", encoding="utf-8").read().split('if MODE == "preview"')[0]; sys.argv = ["fair41.py", "x", "40"]; exec(src)
tot = collections.defaultdict(lambda: collections.Counter())
for p in sorted((T / "runs41").glob("wide_*_*.json")):
    who, seed = p.stem[5:].rsplit("_", 1); seed = int(seed); n, j = load(p.stem, "runs41"); L = j["lines"]["strict"]
    for q in (ORDER[seed * 2 % 9], ORDER[(seed * 2 + 1) % 9]):
        F_ = [f for f in P6 if where(f) == q]; c = [(events(scores([n], np.load(f))[0], L), f.stem) for f in F_]; s = sum(a for a, _ in c); hit = sum(a > 0 for a, _ in c)
        print(f"{p.stem:22s} {q:12s} {s:4d} alarms, in {hit} of {len(c)} recordings; top: " + ", ".join(f"{a} {b[-34:]}" for a, b in sorted(c, reverse=True)[:4] if a), flush=True)
        for a, b in c: tot[q][b] += a
print()
for q, c in tot.items(): t = sum(c.values()); print(q, t, "alarms in all;", "; ".join(f"{b} {a}" for b, a in c.most_common(6) if a))
