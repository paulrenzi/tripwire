"""Tables from pairs41.py: python -I -B sumpairs41.py <tw-audio>"""
import json, sys
import numpy as np
D = [r for s in range(4) for r in json.load(open(f"{sys.argv[1]}/cache/pairs41_{s}.json"))]; K = ("close", "leaving", "likely", "racers", "ten-inch")
for mode in ("twice a second", "once a second"):
    print(f"\n=== scored {mode}: {len(D)} nets, {sum(r[mode]['hours'] for r in D):.0f} net-hours, {sum(r[mode]['pair hours'] for r in D):.0f} pair-hours"); print(f"{'':22s} line  alarms  each post alone/h  " + "  ".join(f"{k:>13s}" for k in K) + "    (same / square)")
    for q in ("one post, 1/h", "one post, 0.2/h", "two posts, 0.2/h", "two posts, 1 a day", "two posts, 1 a week"):
        o = [r[mode][q] for r in D]; h = {k: [x["hear"][k] for x in o if k in x["hear"]] for k in K}; al = np.mean([x["each post alone"] for x in o]) if "each post alone" in o[0] else float("nan")
        print(f"{q:20s} {np.mean([x['line'] for x in o]):6.2f} {sum(x['alarms'] for x in o):6d} {al:12.1f}         " + "  ".join(f"{np.mean(h[k]):5.0%} / {np.mean(np.square(h[k])):4.0%}" for k in K))
print("\nAmazon, recorders running at the same time against the same recorders at different times (joint alarms, pair-hours):")
for r in D:
    a = r["twice a second"].get("amazon")
    if a: print(f"  {r['net']:22s} " + " | ".join(f"line {t}: alone {v['alone']}, same time {v['same time'][0]} in {v['same time'][1]:.0f} h, different {v['different time'][0]} in {v['different time'][1]:.0f} h" for t, v in a.items()))
n = [r for r in D if r["net"] == "wide_none_0"][0]; print("\nThe board's net, wide_none_0:"); [print(f"  {m}, {q}: line {n[m][q]['line']:.2f}, " + ", ".join(f"{k} {v:.0%}" for k, v in n[m][q]["hear"].items())) for m in ("twice a second", "once a second") for q in ("one post, 0.2/h", "two posts, 1 a day", "two posts, 1 a week")]
