"""Put the cnn40.py results side by side, new recipe against old, from runs40/*.json.
   python -I -B compare40.py <tw-audio>"""
import sys, json
from pathlib import Path
R = {}
for p in sorted((Path(sys.argv[1]) / "runs40").glob("*.json")):
    r = json.load(open(p)); a, w = r["name"].split("_", 1); R.setdefault(w, {})[a] = r
    if r["steps"] != 1200: print("!!", p.name, "is only", r["steps"], "steps")
pct = lambda v: f"{v:.0%}"
for line in ("strict", "loose"):
    print(f"\n######## {line} line")
    tot = {"new": [0, 0.], "old": [0, 0.]}; both = [w for w in R if len(R[w]) == 2]; fib = {}; el = {}; ps = {}
    for w, two in R.items():
        for a, r in two.items():
            q = r[line]; fa = sum(q["false alarms"]); air = q["air base alarms"]
            print(f"{w:16s} {a}: false alarms {fa:3d} in {r['hours']:.0f} h by day {q['false alarms']} | everyday sounds: open {q['other open']:.1%}, ESC-50 {q['other old']:.1%} | big planes {pct(q['plane'])}, air base without a plane {sum(air.values())} alarms | roadside {sum(q['road alarms'].values())} in {q['road minutes']:.0f} min | ITU {pct(q['itu'])}")
            if w in both:
                tot[a][0] += fa; tot[a][1] += r["hours"]
                for k, v in q["fiber"].items(): fib.setdefault(k, {}).setdefault(a, []).append(v)
                for k, v in q["electric"].items(): el.setdefault(k, {}).setdefault(a, []).append(v)
                for k, v in q["pass"].items():
                    for c, x in v.items(): ps.setdefault((k, c), {}).setdefault(a, []).append(x)
            for k, v in q.get("real", {}).items(): print(f"{'':16s}   {k}: noticed in {pct(v[0])} of 10 s stretches, {pct(v[1])} of clearly audible time")
            for k, v in q.get("real none", {}).items(): print(f"{'':16s}   {k} with no drone: {v[0]} alarms in {v[1]:.0f} min")
            for k, v in q.get("ten inch", {}).items(): print(f"{'':16s}   ten-inch {k}: {v[0]}/{v[1]} recordings, {pct(v[2])} of the time")
            for k, v in q.get("distance", {}).items(): print(f"{'':16s}   {k} by distance: " + ", ".join(f"{b} ft {pct(x[0])} of {x[1]} s" for b, x in v.items()))
    print(f"\nTotals over the {len(both)} held-out sets that have both recipes ({', '.join(both)}):")
    for a, (n, h) in tot.items(): print(f"  {a}: {n} false alarms in {h:.0f} h = {n / max(h, 1e-9):.2f} an hour, {n / max(h, 1e-9) * 168:.0f} a week")
    for what, D in (("fiber", fib), ("electric", el)):
        for k, v in D.items(): print(f"  {what} {k:32s} " + "   ".join(f"{a}: {sum(x[0] for x in v[a])}/{len(v[a])} runs, {pct(sum(x[1] for x in v[a]) / len(v[a]))} of the time" for a in ("new", "old")))
    for k in sorted({k for k, _ in ps}):
        print(f"  passes {k:17s} " + "   ".join(f"{d} ft " + ", ".join(f"+{L}: {pct(sum(x['new']) / len(x['new']))} vs {pct(sum(x['old']) / len(x['old']))}" for L in (30, 40, 50) for x in [ps[k, f'{d}/{L}']]) for d in (0, 150, 300, 500, 800)))
