"""Both training rounds together: every figure the write-up uses, new recipe against old, with each round shown apart."""
import json
import numpy as np
from pathlib import Path

T = Path("C:/Users/paulm/tw-audio")
J = {r: {p.stem: json.load(open(p)) for p in (T / d).glob("*.json")} for r, d in ((1, "runs40_first"), (2, "runs40"))}
W = sorted(k[4:] for k in J[2] if k.startswith("old_"))
TEN = [w for w in W if w.startswith("feb10")]
print({r: len(v) for r, v in J.items()}, W)


def row(name, f, ws=W, pct=False):
    m = lambda r, a: np.array([f(J[r][f"{a}_{w}"]) for w in ws], float)
    n, o = np.concatenate([m(1, "new"), m(2, "new")]), np.concatenate([m(1, "old"), m(2, "old")])
    d = (m(1, "new") + m(2, "new")) / 2 - (m(1, "old") + m(2, "old")) / 2      # one difference per test set, rounds averaged
    k = 100 if pct else 1
    print(f"{name:44s} new {n.mean() * k:7.2f} ({m(1, 'new').mean() * k:.2f}, {m(2, 'new').mean() * k:.2f})  old {o.mean() * k:7.2f} ({m(1, 'old').mean() * k:.2f}, {m(2, 'old').mean() * k:.2f})"
          f"  diff {d.mean() * k:+.2f} +/- {2 * d.std(ddof=1) / len(d) ** .5 * k:.2f}  new lower in {(n < o).sum()}, higher in {(n > o).sum()} of {len(n)}")


for L in ("strict", "loose"):
    print("=====", L); F = lambda r: r[L]["fiber"]
    sure = ["sure-994341__drone__climbout", "sure-994341__drone__closepass", "sure-994341__drone__takeoff"]; lik = ["likely-994481__drone__departure", "likely-994481__drone__return"]
    row("confirmed fiber close, share of time %", lambda r: np.mean([F(r)[k][1] for k in sure]), pct=True)
    row("probable fiber, share of time %", lambda r: np.mean([F(r)[k][1] for k in lik]), pct=True)
    row("fiber far off, runs that noticed %", lambda r: F(r)["sure-994341__drone__faraway"][0], pct=True)
    row("ten-inch low, recordings of 7", lambda r: r[L]["ten inch"]["low"][0], TEN); row("ten-inch 98 ft, recordings of 6", lambda r: r[L]["ten inch"]["30"][0], TEN)
    row("ten-inch 98 ft, share of time %", lambda r: r[L]["ten inch"]["30"][2], TEN, True)
    row("false alarms an hour", lambda r: sum(r[L]["false alarms"]) / r["hours"]); row("roadside alarms in 23 min", lambda r: sum(r[L]["road alarms"].values()))
    row("air base without a plane, alarms", lambda r: sum(r[L]["air base alarms"].values())); row("planes %", lambda r: r[L]["plane"], pct=True)
    row("everyday sounds, open %", lambda r: r[L]["other open"], pct=True); row("everyday sounds, ESC-50 %", lambda r: r[L]["other old"], pct=True); row("ITU %", lambda r: r[L]["itu"], pct=True)
    row("fiber passes 37 mph, all %", lambda r: np.mean([x for k in ("fiber", "fiber2") for x in r[L]["pass"][f"{k} at 37 mph"].values()]), pct=True)
    for rd in ((1,), (2,), (1, 2)):                                              # each different outdoor hour counted once
        D = {}
        for r in rd:
            for w in W:
                for a in ("new", "old"):
                    q = J[r][f"{a}_{w}"]
                    for i, (d, n) in enumerate(zip(q[L]["days"], q[L]["false alarms"])): D.setdefault((w[-1], i, d), {}).setdefault(a, []).append(n)
        s = {a: sum(np.mean(v[a]) for v in D.values()) for a in ("new", "old")}; print(f"rounds {rd}: {len(D)} different hours, " + ", ".join(f"{a} {v:.2f} = {v / len(D) * 168:.0f} a week" for a, v in s.items()))
    for snd in ("fiber", "ten"):
        for lead in (30, 40, 50):
            print(f"  pass {snd:5s} 37 mph lead {lead}: " + "  ".join(f"{d} ft {100 * np.mean([J[r]['new_' + w][L]['pass'][f'{snd} at 37 mph'][f'{d}/{lead}'] for r in (1, 2) for w in (W if snd == 'fiber' else TEN)] + ([J[r]['new_fraun_2'][L]['pass'][f'{snd} at 37 mph'][f'{d}/{lead}'] for r in (1, 2)] if snd == 'fiber' else [])):.0f}%" for d in (0, 150, 300, 500, 800)))
    for k in ("phantom4", "fmavic", "align"): print("  distance", k, {b: f"{100 * np.mean([J[r]['new_fraun_2'][L]['distance'][k][b][0] for r in (1, 2)]):.0f}% of {J[1]['new_fraun_2'][L]['distance'][k][b][1]} s" for b in J[1]["new_fraun_2"][L]["distance"][k]})
    X = {}
    for r in (1, 2):
        for n, q in J[r].items():
            if n.startswith("new"):
                for c, (a, b) in q[L]["fools"].items(): X.setdefault(c, []).append(a / b)
    N = sum(n.startswith("new") for r in (1, 2) for n in J[r]); print("  fooled by:", ", ".join(f"{c} {sum(v) / N:.0%}" for c, v in sorted(X.items(), key=lambda t: -sum(t[1]))[:8]))
