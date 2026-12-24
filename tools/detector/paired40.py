"""new minus old, run by run (same held-out set, same split of days), so a steady gain can be told from scatter."""
import json, sys, numpy as np
from pathlib import Path
J = {p.stem: json.load(open(p)) for p in Path(sys.argv[1]).glob("runs40/*.json")}; W = sorted(k[4:] for k in J if k.startswith("old_"))
def show(name, f, ws=W):
    a = np.array([f(J["new_" + w]) for w in ws], float); b = np.array([f(J["old_" + w]) for w in ws], float); d = a - b; se = d.std(ddof=1) / len(d) ** .5
    print(f"  {name:46s} new {a.mean():7.3f}  old {b.mean():7.3f}  diff {d.mean():+.3f} +/- {2 * se:.3f} (2 s.e.)  new higher in {(d > 0).sum()}, lower in {(d < 0).sum()} of {len(d)}")
for L in ("strict", "loose"):
    print(L); g = lambda k: (lambda r: r[L][k])
    show("false alarms an hour", lambda r: sum(r[L]["false alarms"]) / r["hours"]); show("everyday sounds, open set", g("other open")); show("everyday sounds, ESC-50", g("other old")); show("roadside alarms in 23 min", lambda r: sum(r[L]["road alarms"].values())); show("air base without a plane, alarms", lambda r: sum(r[L]["air base alarms"].values())); show("ITU flights noticed", g("itu"))
    sure = [k for k in J["new_feb10_0"][L]["fiber"] if k.startswith("sure") and "faraway" not in k]; lik = [k for k in J["new_feb10_0"][L]["fiber"] if k.startswith("likely")]; far = [k for k in J["new_feb10_0"][L]["fiber"] if "faraway" in k]
    show("fiber confirmed close: share of time", lambda r: np.mean([r[L]["fiber"][k][1] for k in sure])); show("fiber probable: share of time", lambda r: np.mean([r[L]["fiber"][k][1] for k in lik])); show("fiber far off: noticed", lambda r: r[L]["fiber"][far[0]][0])
    for sp in ("37", "60"): show(f"fiber+fiber2 passes {sp} mph, all distances", lambda r: np.mean([x for k in ("fiber", "fiber2") for x in r[L]["pass"][f"{k} at {sp} mph"].values()]))
    T = [w for w in W if w.startswith("feb10")]
    show("ten-inch, 98 ft: recordings of 6", lambda r: r[L]["ten inch"]["30"][0], T); show("ten-inch, 98 ft: share of time", lambda r: r[L]["ten inch"]["30"][2], T); show("ten-inch, low: share of time", lambda r: r[L]["ten inch"]["low"][2], T)
    for k in ("feb10 DJImic2", "feb10 RoeiIphone12MaxPro"): show(k + " 10 s stretches", lambda r: r[L]["real"][k][0], T); show(k + " audible time", lambda r: r[L]["real"][k][1], T)
    show("ten passes 37 mph, all distances", lambda r: np.mean(list(r[L]["pass"]["ten at 37 mph"].values())), T)
N = [w for w in W]; print("distinct test hours by day, strict: new", {d: 0 for d in []}); D = {}
for w in W:
    for a in ("new", "old"):
        r = J[f"{a}_{w}"]
        for i, (d, n) in enumerate(zip(r["strict"]["days"], r["strict"]["false alarms"])): D.setdefault((w[-1], i, d), {}).setdefault(a, []).append(n)
print(len(D), "distinct hours;", {a: round(sum(np.mean(v[a]) for v in D.values()), 2) for a in ("new", "old")}, "false alarms over them, averaging repeat runs of the same hour"); print({f"seed{k[0]} {k[2]} #{k[1]}": v for k, v in D.items() if any(map(sum, v.values()))})
