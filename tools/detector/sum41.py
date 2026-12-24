"""Averages and pair-by-pair differences from fair41.py's output.  sum41.py [pairs.txt.json]
Every row compares nets of the same held-out set and seed, on the same hours, so 'diff' is like for like."""
import json, sys
import numpy as np
G = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/paulm/tw-audio/runs41/pairs.txt.json"))
K = {a: {o["name"].split("_", 1)[1]: o for o in v} for a, v in G.items() if v}; A = K["wide"]
def own(o, key, ny): return float(np.mean([v for q, v in o[key].items() if (q == "new york") == ny]))
M = {"own line, new places /h": lambda o: own(o, "own line", False), "own line, new york /h": lambda o: own(o, "own line", True), "own line, new places, merged /h": lambda o: own(o, "own calls", False), "own line, new york, merged /h": lambda o: own(o, "own calls", True), "own line, siren alarms in 23 min": lambda o: o["own road"]}
for r in ("1.0", "0.2", "1 merged", "0.2 merged"):
    for k in ("sure close", "sure distant", "far", "likely", "racers", "mavic", "ten inch", "road alarms", "aircraft"): M[f"{r}/h: {k}"] = lambda o, r=r, k=k: o[r].get(k)
for m, g in M.items():
    t = []
    for b in ("first", "new", "old"):
        d = np.array([(g(o), g(K[b][n])) for n, o in A.items() if n in K.get(b, {}) and g(o) is not None and g(K[b][n]) is not None])
        if len(d): e = d[:, 0] - d[:, 1]; t.append(f"{b} {d[:, 1].mean():6.3f} (diff {e.mean():+.3f} +- {e.std(ddof=1) / len(e) ** .5:.3f}, {(e > 0).sum()} up {(e < 0).sum()} down)")
    v = [g(o) for o in A.values() if g(o) is not None]; print(f"{m:34s} wide {np.mean(v):6.3f} of {len(v)} | " + " | ".join(t))
q = {}
for n, o in A.items():
    for p, v in o["own calls"].items(): q.setdefault(p, []).append(v)
print("wide, merged alarms an hour at its own line, by place:", {p: [round(x, 2) for x in v] for p, v in q.items()})
