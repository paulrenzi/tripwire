"""The forward zone: a warning row for one mile of front, for a year, with no post placed by hand.

The row sits about a mile ahead of the front positions, so a drone at 60 mph is heard 65 s out. Each point
on it gets one, two or three darts. This compares the ways of getting the darts there:

  carried in     today's plan: people walk the darts in, and a small quad beside the unit lays them
  rides forward  the darts come up on a supply robot that is going anyway; a small quad at the position lays them
  heavy drone    one heavy drone lays the whole row in a flight, from where its crew already launches supply.
                 That launch point is inside the zone too (see reach), so its darts also come up by robot

and, for each, the battery (one cell, two, or two with small panels on the dart's sides), the way the warning
gets home, how far a dart hears, and how high the drone lets go. It runs three years a day at a time and
reports the last two: darts wear out, get lost and get replaced, fibres get cut, drones don't come back.

    py forward_zone.py [--runs 200] [--seed 7]

Stdlib only, under a minute. ASSUME marks a planning number nobody has measured. SOURCE marks one from public
reporting, listed in docs/PLAYBOOK-DRONE-DETECTION.md section 3.
"""
import functools, math, multiprocessing, os, random, sys
import lay_model as lm

MILE, G_LB, G_OZ = 5280.0, 453.6, 28.35

# ---- the row --------------------------------------------------------------------------------
OVERLAP = 0.8                 # neighbours' hearing overlaps, so a pass between them is heard, not grazed (row_size.py)
HOP = lm.HOP * 0.98           # 960 ft: the radio hop between points on the row
ZONE_MI = (9.3, 15.5)         # how deep the forward zone runs behind the front line SOURCE
P_LAND = lm.P_UPRIGHT         # a dart lands upright and working ASSUME (T10)

# ---- what goes wrong ------------------------------------------------------------------------
P_LOST_DAY = 0.005            # a dart lost to shelling, vehicles or people, a day. A pure guess (as in route_model.py)
P_CUT_DAY = 0.01              # a 1.2 mi fibre cut, a day; longer fibres in proportion. A pure guess (as in route_model.py)
FIBRE_MI = 1.2                # row to position, with slack
P_ROBOT_LOST = 0.25           # cargo that never arrives by robot, to the position or to the heavy drone's crew ASSUME: one battalion says "over 50%" of its evacuation runs succeed SOURCE
P_QUAD_LOST = lm.P_DRONE_LOSS # small quad, a flight ASSUME
P_HEAVY_LOST = 0.023          # heavy drone, a flight: the middle of 1.4-3.3% SOURCE

# ---- the battery ----------------------------------------------------------------------------
USE_DAY = 3.8 * 24            # mAh a day, nRF52840 always listening (power_budget.py)
CELL = 3500 * 0.8
SUN_UA = (63, 116, 184, 238, 288, 310, 304, 286, 236, 170, 89, 56)   # mAh a day from four side panels in the open, eastern Ukraine, January first (fin_solar.py)
SHADE = 0.5                   # share of that sun a dart in grass or by a tree line gets ASSUME
# A single-use D cell, ER34615: "19 Ah" on the label, about 16.5 Ah at 5 mA (Jauch, Ultralife and EVE sheets) SOURCE, 20% off for cold.
# It can't be recharged, so panels only carry the dart while the sun is up: mAh a day covered, by month (fin_solar.py's sun, four panels)
D_CELL, D_EXTRA_G = 16500 * 0.8, 77.0                                # 115 g cell for a 48 g one, and 10 g of wider body ASSUME
D_SUN = {0: (0,) * 12, 1.0: (22, 30, 40, 46, 53, 56, 55, 50, 44, 36, 28, 22), .5: (16, 25, 35, 42, 49, 52, 51, 47, 40, 32, 21, 15), .25: (10, 17, 27, 35, 42, 46, 45, 42, 34, 25, 13, 8)}
SWAP_LEFT = 10                # on a visit, also replace a dart with fewer days left than this ASSUME

# ---- money, small batch, our cost ASSUME ----------------------------------------------------
DART_USD = {1: 37.0, 2: 43.0} # parts $32 and $38 (cad/onetube), plus $5 to assemble
PANELS_USD, PANELS_G = 6.5, 25.0
CLOTH_USD, CLOTH_G = 0.5, 4.0
FIBRE_USD_MI, SPOOL_USD, END_USD = 48.0, 15.0, 20.0   # fibre SOURCE; spool, laser and driver; the box at the home end
FIBRE_G_MI = 105.0            # bare fibre; a 1.2 mi spool with its laser is lay_model's 157 g
# The same dart from Alibaba-class suppliers, 1,000 at a time, before shipping and duty (bulk_parts.py lists every part and its
# source). Asking prices SOURCE, not quotes. "set" is the four-panel set; a case can carry one or two of them
BULK_DART_USD = {1: 19.6, 2: 22.1, "D": 20.93}
KITS = {"today": dict(dart=DART_USD, set=PANELS_USD, spool=SPOOL_USD, end=END_USD, quad=920.0, box=0.0),
        "bulk": dict(dart=BULK_DART_USD, set=2.6, spool=11.0, end=3.0, quad=340.0, box=40.0)}   # the home box stays; a new fibre plugs into it
KITS["bulk+30%"] = {k: {n: 1.3 * u for n, u in v.items()} if isinstance(v, dict) else 1.3 * v for k, v in KITS["bulk"].items()}
SUPPLY_LB = 33.0              # a heavy supply drone's load SOURCE
ROBOT_USD, ROBOT_LB = 14000.0, 500.0   # middle of $8,000-20,000 and 440-660 lb SOURCE

# ---- people ASSUME --------------------------------------------------------------------------
WALK_MI, WALK_MPH, CARRY_LB = 7.0, 2.0, 40.0   # soldiers walk 5-9 mi in at night SOURCE; the pace and full 40 lb loads are guesses
QUAD_OUT_H = 5.0 / 60         # one person outside to swap the pack and reload, each small-quad flight
HEAVY_OUT_H = 2 * 10.0 / 60   # two people for ten minutes at the heavy drone's own launch site, each flight
FETCH_H = 10.0 / 60           # one person fetches a fibre's home end dropped at the position, like any supply drop


class Craft:
    """A multirotor, with lay_model.py's power equations. Weights in grams, distances in feet."""
    def __init__(s, name, empty_g, hover_min, hover_g, pack_wh, disk_m2, cda, vmax, rack, max_g, cruise, usd, p_lost, wear):
        s.name, s.empty, s.hmin, s.hg, s.wh, s.disk, s.cda, s.vmax = name, empty_g, hover_min, hover_g, pack_wh, disk_m2, cda, vmax
        s.rack, s.max_g, s.cruise, s.usd, s.p_lost, s.wear = rack, max_g, cruise, usd, p_lost, wear

    def hover(s, m): return s.hmin * 60 * (s.hg / m) ** 1.5          # seconds on a full pack

    def ratio(s, m, mph):
        v, wt = mph * 0.44704, m / 1000 * 9.81
        drag = 0.5 * lm.RHO * s.cda * v * v; thrust = math.hypot(wt, drag)
        q = (v / math.sqrt(thrust / (2 * lm.RHO * s.disk))) ** 2
        ind = (thrust / wt) * math.sqrt((-q + math.sqrt(q * q + 4)) / 2)
        return lm.PROFILE + (1 - lm.PROFILE) * ind + drag * v / lm.ETA / (s.wh / (s.hover(m) / 3600))

    def leg(s, ft, m, tail_mph):
        """Seconds and battery share for a leg, at the cheapest airspeed. tail_mph < 0 is a headwind."""
        if ft < 1: return 0.0, 0.0
        best = None
        for va in range(12, int(s.vmax) + 1):
            gs = va + tail_mph
            if gs < 3: continue
            t = ft / (gs * MILE / 3600); e = t * s.ratio(m, va) / s.hover(m) / WARM
            if best is None or e < best[1]: best = (t, e)
        return best or (1e9, 1e9)

    def trip(s, load_g, drops, out_ft, release):
        """One flight: out with the wind behind, along the row dropping, home against wind and gust.
        drops: [(x along the row, darts, grams each)]. Returns battery share, seconds."""
        m = s.empty + load_g; used = t = 0.0
        def burn(sec, k=1.0):
            nonlocal used, t
            used += sec * k / s.hover(m) / WARM; t += sec
        burn(s.cruise / lm.V_UP, lm.CLIMB_K)
        at = (0.0, 0.0)
        for x, n, g in drops:
            to = (x, out_ft); d = math.dist(at, to); up = (to[1] - at[1]) / d if d else 0
            a, b = s.leg(d, m, WIND * up); t += a; used += b; at = to
            low = release < s.cruise
            if low: burn((s.cruise - release) / lm.V_DN)
            for i in range(n):
                burn(lm.SETTLE_S + (lm.LISTEN_S if low and i < n - 1 else 0)); m -= g            # the last reply overlaps the climb
            if low: burn((s.cruise - release) / lm.V_UP, lm.CLIMB_K)
            else: burn(FALL_S + lm.LISTEN_S)                                                     # one wait a point for the replies
        a, b = s.leg(math.dist(at, (0, 0)), m, -(WIND + GUST)); t += a; used += b
        burn(s.cruise / lm.V_DN + 10)
        return used, t


FALL_S = 7.0                                             # a dart under its cloth from 262 ft (high_drop.py)
WIND, GUST = 9.0, 5.0                                     # lay_model's example day
WARM = lm.cold_factor(30, True)
QUAD = Craft("small quad", lm.ANCHOR_G + lm.HARNESS_G + lm.KIT_G, lm.ANCHOR_MIN, lm.ANCHOR_G, lm.PACK_WH, lm.DISK_M2, lm.CDA_M2,
             lm.VA_MAX, lm.CAPACITY, 1500.0, lm.CRUISE_AGL, 920.0, P_QUAD_LOST, 0.30)
# Heavy drone: 33 lb empty, a 22 lb 2,000 Wh pack and 5.8 kW to hover at 88 lb SOURCE (Defence Ukraine's sum); so 41.9 min at 55 lb.
# Rack, rotor area (six 30 in props), drag and pack wear ASSUME
HEAVY = Craft("heavy drone", 25000.0 + 1400.0, 2000 / 5800 * 60 * (40 / 25) ** 1.5, 25000.0, 2000.0, 2.74, 0.4,
              30.0, 60, 15000.0 - 1400.0, 200.0, 8600.0, P_HEAVY_LOST, 8.0)


def spacing(hear):
    g = math.sqrt(hear ** 2 - lm.ALT ** 2); s = min(2 * g * OVERLAP, HOP)
    return s, lm.NEED - math.sqrt(max(0.0, g * g - s * s / 4))


class Case:
    def __init__(c, way, cells=2, sun=False, m=3, need=2, hear=400.0, link="fiber", tips=2, high=True, rear_mi=ZONE_MI[0], **k):
        c.way, c.cells, c.sun, c.m, c.need, c.hear, c.link, c.tips = way, cells, sun, m, need, hear, link, tips
        c.lost, c.cut, c.p_land = k.get("lost", P_LOST_DAY), k.get("cut", P_CUT_DAY), k.get("p_land", P_LAND)
        c.p_heavy, c.shade, c.use = k.get("p_heavy", P_HEAVY_LOST), k.get("shade", SHADE), k.get("use", USE_DAY)
        c.sets, c.kit, c.p_robot = k.get("sets", 1) if sun else 0, KITS[k.get("kit", "today")], k.get("p_robot", P_ROBOT_LOST)
        c.ride = k.get("ride", "robot")                             # what brings the darts up to the position: a supply robot or a supply drone
        c.craft = HEAVY if way == "heavy" else QUAD
        c.craft_usd = HEAVY.usd if way == "heavy" else c.kit["quad"]
        c.release = c.craft.cruise if way == "heavy" and high else lm.DROP_AGL
        cloth = way == "heavy" and high
        d = cells == "D"; c.full = D_CELL if d else CELL * cells
        c.sun_day = tuple(v - c.use for v in D_SUN[c.shade if c.sets else 0]) if d else tuple(v * c.shade * c.sets - c.use for v in SUN_UA)
        c.g = (lm.DART_KITS[1] + D_EXTRA_G if d else lm.DART_KITS[cells]) + PANELS_G * c.sets + (CLOTH_G if cloth else 0)
        c.usd = c.kit["dart"][cells] + c.kit["set"] * c.sets + (CLOTH_USD if cloth else 0)
        c.step, c.out = spacing(hear)
        n = math.ceil(MILE / c.step - 1e-9)
        c.sites = [(-MILE / 2 + (i + .5) * MILE / n, m, need) for i in range(n)]
        c.fibre_mi = {"fiber": FIBRE_MI, "rear": (rear_mi + c.out / MILE) * 1.1, "radio": 0.0}[link]
        if link == "radio":                                          # pairs of relays back to the position, one trunk a mile
            c.tips = 0; k_ = math.ceil(c.out / HOP) - 1
            c.sites += [(0.0, 2, 1)] * k_
        c.tip_g = c.g + lm.TIP_EXTRA_G + FIBRE_G_MI * max(0, c.fibre_mi - FIBRE_MI)
        c.tip_usd = c.usd + c.fibre_mi * FIBRE_USD_MI + c.kit["spool"] + c.kit["end"] if c.tips else 0.0
        c.p_cut = 1 - (1 - c.cut) ** (c.fibre_mi / FIBRE_MI)

    @functools.lru_cache(None)
    def fits(c, plan, tip):
        """Can one small-quad flight lay this plan ((x, darts), ...), a tip first if `tip`, and get home with the reserve?"""
        n = sum(k for _, k in plan); load = n * c.g + tip * c.tip_g
        if n + tip > c.craft.rack or load > c.craft.max_g: return False
        drops = ([(plan[0][0] if plan else 0.0, 1, c.tip_g)] if tip else []) + [(x, k, c.g) for x, k in plan]
        return c.craft.trip(load, drops, c.out, c.release)[0] <= 1 - lm.RESERVE


def visit(c, rng, want, tips, tally):
    """Lay `want` = {site: darts} and `tips` new fibres. Returns {site: darts standing}, fibres standing."""
    up = {s: 0 for s in want}; todo = [s for s in sorted(want) for _ in range(want[s])]; up_tips = 0
    if c.way == "heavy":
        while todo or tips:
            load = min(c.craft.rack, len(todo) + max(2, math.ceil(.25 * len(todo))), int((c.craft.max_g - tips * c.tip_g) / c.g))
            tally["flights"] += 1; tally["out_h"] += HEAVY_OUT_H
            if rng.random() < c.p_heavy: tally["lost"] += 1; tally["darts"] += load; tally["tips"] += tips; continue
            tally["tips"] += tips; tally["out_h"] += FETCH_H * tips
            good = sum(rng.random() >= lm.P_SNAG and rng.random() < c.p_land for _ in range(tips)); up_tips += good; tips = 0
            left = load
            while todo and left:
                left -= 1; tally["darts"] += 1
                if rng.random() < c.p_land: up[todo.pop(0)] += 1
            if not any(c.short(s, up, want) for s in want): break       # the odd missing third dart waits for the next visit
        return up, up_tips
    while todo or tips:
        tip = 1 if tips else 0; k = min(c.craft.rack - tip, len(todo))
        def plan(k):
            d = {}
            for s in todo[:k]: d[s] = d.get(s, 0) + 1
            return tuple((c.sites[s][0], n) for s, n in d.items())
        while k > 1 - tip and not c.fits(plan(k), tip): k -= 1
        assert c.fits(plan(k), tip), "one dart does not fit a battery"
        tally["flights"] += 1; tally["out_h"] += QUAD_OUT_H; tally["tips"] += tip
        if rng.random() < c.craft.p_lost: tally["lost"] += 1; tally["darts"] += k; continue
        if tip and rng.random() >= lm.P_SNAG and rng.random() < c.p_land: up_tips += 1; tips -= 1
        for _ in range(k):
            tally["darts"] += 1
            if rng.random() < c.p_land: up[todo.pop(0)] += 1
    return up, up_tips


def short(c, s, up, want): return up[s] + (c.sites[s][1] - want[s]) < c.sites[s][2]
Case.short = short


def year(c, rng, years=3):
    """Run the row day by day; count the last years-1 years. A dart is its charge in mAh."""
    full = c.full; row = [[] for _ in c.sites]; fib = []; day0 = rng.randrange(365)
    tally = dict(flights=0, lost=0, darts=0, tips=0, out_h=0.0, visits=0, lb=0.0); ok = days = 0
    for d in range(365 * years):
        if d == 365: tally = dict.fromkeys(tally, 0); ok = days = 0
        mon = int(((d + day0) % 365) / 30.4167)
        gain = c.sun_day[mon]
        for i, ds in enumerate(row):
            row[i] = [min(full, q + gain) for q in ds if q + gain > 0 and rng.random() >= c.lost]
        fib = [min(full, q + gain) for q in fib if q + gain > 0 and rng.random() >= c.lost and rng.random() >= c.p_cut]
        down = any(len(ds) < c.sites[i][2] for i, ds in enumerate(row)) or (c.tips > 0 and not fib)
        ok += not down; days += 1
        if not down: continue
        left = SWAP_LEFT * max(0.0, -gain); before = dict(tally)
        row = [[q for q in ds if q >= left] for ds in row]; fib = [q for q in fib if q >= left]
        want = {i: c.sites[i][1] - len(ds) for i, ds in enumerate(row) if len(ds) < c.sites[i][1]}
        nt = c.tips - len(fib)
        up, t = visit(c, rng, want, nt, tally)
        for i, n in up.items(): row[i] += [full] * n
        fib += [full] * t
        tally["visits"] += 1
        lb = ((tally["darts"] - before["darts"]) * c.g + (tally["tips"] - before["tips"]) * c.tip_g) / G_LB
        tally["lb"] += lb
    y = years - 1
    r = {k: v / y for k, v in tally.items()}
    r["walk_h"] = r["lb"] / CARRY_LB * 2 * WALK_MI / WALK_MPH if c.way == "carried" else 0.0
    r["ok"] = ok / days
    goods = r["darts"] * c.usd + r["tips"] * c.tip_usd
    if c.ride == "drone":                                            # sharing full 33 lb supply loads; losses on the way to the drone's crew aren't counted
        p = c.p_heavy; goods = goods / (1 - p); r["freight"] = r["lb"] / (1 - p) / SUPPLY_LB * (p * HEAVY.usd + HEAVY.wear)
    elif c.way != "carried": goods = goods / (1 - c.p_robot); r["freight"] = r["lb"] / (1 - c.p_robot) / ROBOT_LB * c.p_robot * ROBOT_USD
    else: r["freight"] = 0.0
    r["goods"], r["craft"] = goods, r["lost"] * c.craft_usd + r["flights"] * c.craft.wear
    r["usd"] = goods + r["craft"] + r["freight"] + (c.kit["box"] if c.tips else 0.0)
    return r


def run(c, runs, seed):
    return DONE.pop(0) if DONE else _run((c, runs, seed))


DONE = []                                                    # results worked out ahead by the pool, in the order main() asks


def _run(a):
    c, runs, seed = a
    rng = random.Random(seed); rs = [year(c, rng) for _ in range(runs)]
    return {k: sum(r[k] for r in rs) / runs for k in rs[0]}


def reach(c, wind, gust, topup=False):
    """How far behind the FRONT LINE the heavy drone can launch, lay the row (or top it up) and get home with 20% left.
    Returns miles (None = can't), the load in grams, and minutes in the air."""
    global WIND, GUST
    keep = WIND, GUST; WIND, GUST = wind, gust
    try: return _reach(c, topup)
    finally: WIND, GUST = keep


def _reach(c, topup):
    drops = [(x, 1, c.g) for x, _, _ in c.sites[::2]] if topup else [(x, m, c.g) for x, m, _ in c.sites]
    n = math.ceil(1.25 * sum(d[1] for d in drops)); load = n * c.g + (1 if topup else c.tips) * c.tip_g
    if load > c.craft.max_g: return None, load, 0
    lo, hi = 0.0, 30.0
    f = lambda mi: c.craft.trip(load, drops, c.out + mi * MILE, c.release)[0]
    if f(0) > 1 - lm.RESERVE: return None, load, 0
    while hi - lo > .02:
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if f(mid) <= 1 - lm.RESERVE else (lo, mid)
    return lo, load, c.craft.trip(load, drops, c.out + lo * MILE, c.release)[1] / 60


def first_lay(c, runs, seed):
    """An empty row to a whole one: average flights, darts, tips and people-hours at launch or fetching."""
    rng = random.Random(seed); tot = dict(flights=0, lost=0, darts=0, tips=0, out_h=0.0)
    for _ in range(runs): visit(c, rng, {i: m for i, (_, m, _) in enumerate(c.sites)}, c.tips, tot)
    return {k: v / runs for k, v in tot.items()}


def check_quad():
    """The small quad here must use what lay_model.py's own flight uses, on the same three drops."""
    sec = lm.Sector({"enemy_edge": [[-9e4, 9e4], [9e4, 9e4]], "wind": {"mph": WIND, "toward_deg": 0, "gust_margin_mph": GUST}, "air_temp_f": 30, "packs_warmed": True})
    old, lm.LAUNCH = lm.LAUNCH, (0.0, 0.0)
    try:
        f = lm.Flight(sec, 3, sec.wind)
        for x in (-900.0, 0.0, 900.0): f.go((x, 5300.0)); f.drop()
        a = f.used + f.home_cost()                              # lay_model plans the way home against the gust, and so does trip()
    finally: lm.LAUNCH = old
    b = QUAD.trip(3 * lm.DART_G, [(x, 1, lm.DART_G) for x in (-900.0, 0.0, 900.0)], 5300.0, lm.DROP_AGL)[0]
    assert abs(a - b) < .02 * a, (a, b)
    return a, b


def main(argv):
    """Twice through report(): once to list the cases, then again with every case already worked out in parallel."""
    global run
    real, asked = run, []
    def note(c, runs, seed): asked.append((c, runs, seed)); return dict.fromkeys(("flights", "lost", "darts", "tips", "out_h", "visits", "lb", "walk_h", "ok", "freight", "goods", "craft", "usd"), 0.0)
    run = note; report(argv, dry=True); run = real
    with multiprocessing.Pool(min(8, os.cpu_count() or 1)) as p: DONE.extend(p.map(_run, asked, chunksize=1))
    report(argv)
    assert not DONE


def report(argv, dry=False):
    runs = int(argv[argv.index("--runs") + 1]) if "--runs" in argv else 200
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 7
    md = []
    def say(x=""):
        if not dry: print(x, flush=True)
        md.append(x)
    HEAD = "| Case | Visits a year | Flights | Darts | Fibers | Drones lost | Cost a year | Walking in, h | At launch or fetching, h | Row whole, days |\n|---|---|---|---|---|---|---|---|---|---|"
    def row(label, c):
        r = run(c, runs, seed)
        say("| %s | %.1f | %.0f | %.0f | %.1f | %.2f | $%s | %.0f | %.1f | %.0f%% |" % (label, r["visits"], r["flights"], r["darts"], r["tips"], r["lost"],
            format(int(round(r["usd"], -2)), ","), r["walk_h"], r["out_h"], 100 * r["ok"]))
        return r
    say("# One mile of front, one year, no post placed by hand (%d runs each)" % runs); say()
    say("Row points a mile, darts laid, and where the row sits:"); say()
    say("| A dart hears | Points a mile | Apart | Row is ahead of the position |"); say("|---|---|---|---|")
    for h in (656, 400, 200):
        c = Case("heavy", hear=h); say("| %d ft | %d | %.0f ft | %.2f mi |" % (h, len(c.sites), MILE / len(c.sites), c.out / MILE))
    say(); say("## The ways of laying it"); say("Three darts a point, hearing 400 ft, two fibers a mile to the position."); say(); say(HEAD)
    for lab, kv in (("one cell", dict(cells=1)), ("two cells", dict(cells=2)), ("two cells and side panels", dict(cells=2, sun=True))):
        for w, l in (("carried", "Carried in by people, small quad"), ("rides", "Rides up by robot, small quad"), ("heavy", "Rides up by robot, heavy drone")):
            row("%s: %s" % (l, lab), Case(w, **kv))
    say(); say("## Battery (small quad from the position)"); say(); say(HEAD)
    row("One cell and side panels", Case("rides", cells=1, sun=True)); row("**Two cells and side panels, half shade**", Case("rides", sun=True))
    row("  same, open sun", Case("rides", sun=True, shade=1.0)); row("  same, drawing half as much again", Case("rides", sun=True, use=USE_DAY * 1.5))
    say(); say("## The first lay, two cells and side panels"); say()
    say("| Laid by | Flights | Darts | Fibers | Drones lost | People at launch or fetching, h |"); say("|---|---|---|---|---|---|")
    for w, l in (("rides", "Small quad"), ("heavy", "Heavy drone")):
        r = first_lay(Case(w, sun=True), 1 if dry else 2000, seed); say("| %s | %.1f | %.0f | %.1f | %.2f | %.1f |" % (l, r["flights"], r["darts"], r["tips"], r["lost"], r["out_h"]))
    say(); say("## Darts at each point (small quad, two cells and side panels)"); say(); say(HEAD)
    row("One, no second post to agree", Case("rides", sun=True, m=1, need=1)); row("Two, one may fail", Case("rides", sun=True, m=2, need=1))
    row("Two, both needed", Case("rides", sun=True, m=2, need=2)); row("**Three, two needed**", Case("rides", sun=True)); row("Four, two needed", Case("rides", sun=True, m=4))
    say(); say("## The way home (small quad, two cells and side panels)"); say(); say(HEAD)
    row("**Two fibers to the position, 1.2 mi**", Case("rides", sun=True)); row("One fiber to the position", Case("rides", sun=True, tips=1))
    row("Two fibers to the rear, 9.3 mi back (heavy drone, if it could fly that far)", Case("heavy", sun=True, link="rear")); row("Two fibers to the rear, 15.5 mi back (the same)", Case("heavy", sun=True, link="rear", rear_mi=ZONE_MI[1]))
    row("Radio relays to the position, no fiber", Case("rides", sun=True, link="radio"))
    say(); say("## If the guesses are wrong (small quad, two cells and side panels)"); say(); say(HEAD)
    row("**The plan: hearing 400 ft**", Case("rides", sun=True)); row("Hearing 656 ft", Case("rides", sun=True, hear=656)); row("Hearing 200 ft", Case("rides", sun=True, hear=200))
    row("Darts lost 1% a day, not 0.5%", Case("rides", sun=True, lost=.01)); row("Darts lost 0.1% a day", Case("rides", sun=True, lost=.001))
    row("Fibers cut 5% a day, not 1%", Case("rides", sun=True, cut=.05)); row("70% land upright, not 85%", Case("rides", sun=True, p_land=.7))
    row("Laid by heavy drone, 1.4% lost a flight", Case("heavy", sun=True, p_heavy=.014)); row("Laid by heavy drone, 3.3% lost a flight", Case("heavy", sun=True, p_heavy=.033)); row("Laid by heavy drone, 10% lost a flight", Case("heavy", sun=True, p_heavy=.10))
    say(); say("## The same row on bulk parts (small quad, rides up by robot)")
    say("Alibaba-class asking prices at 1,000 darts, before shipping and duty; parts and sources in bulk_parts.py."); say(); say(HEAD)
    B = dict(sun=True, kit="bulk"); T = dict(B, sets=2); L = dict(B, cells="D")
    row("Today's parts, two cells and four panels", Case("rides", sun=True)); row("Bulk parts, two cells and four panels", Case("rides", **B))
    row("One cell and eight panels (goes dark in 6 winters of 11)", Case("rides", **dict(T, cells=1))); row("**Two cells and eight panels (1 winter of 11)**", Case("rides", **T))
    row("Single-use D cell, no panels", Case("rides", cells="D", kit="bulk")); row("Single-use D cell and four panels", Case("rides", **L))
    say(); say("Two cells and eight panels, taking more out:"); say(); say(HEAD)
    row("One fiber, not two", Case("rides", **dict(T, tips=1))); row("Radio relays and no fiber", Case("rides", **dict(T, link="radio")))
    row("**Darts ride up on supply drones, not robots**", Case("rides", **dict(T, ride="drone"))); row("  same, 10% of those drones lost a flight, not 2.3%", Case("rides", **dict(T, ride="drone", p_heavy=.10)))
    row("  same, 2.3% lost, hearing 200 ft", Case("rides", **dict(T, ride="drone", hear=200))); row("Supply drones and one fiber", Case("rides", **dict(T, ride="drone", tips=1)))
    row("Today's parts and four panels, but on supply drones", Case("rides", sun=True, ride="drone"))
    row("Two darts a point, either one can raise the alarm", Case("rides", **dict(T, m=2, need=1)))
    for lab, X in (("two cells and eight panels", T),):
        say(); say("If the guesses are wrong (%s, two fibers):" % lab); say(); say(HEAD)
        row("Hearing 200 ft", Case("rides", **dict(X, hear=200))); row("Hearing 656 ft", Case("rides", **dict(X, hear=656)))
        row("Three-quarter shade, not half", Case("rides", **dict(X, shade=.25))); row("Drawing half as much again", Case("rides", **dict(X, use=USE_DAY * 1.5)))
        row("Darts lost 1% a day, not 0.5%", Case("rides", **dict(X, lost=.01))); row("Fibers cut 5% a day, not 1%", Case("rides", **dict(X, cut=.05)))
        row("70% land upright, not 85%", Case("rides", **dict(X, p_land=.7))); row("Every bulk price 30% too low", Case("rides", **dict(X, kit="bulk+30%")))
    say(); say("## Where the heavy drone can launch from"); say()
    say("20% of the battery left at landing. Windy: 9 mph toward the enemy and a 5 mph gust, so the way home is upwind."); say()
    say("| Load | Weight | Lets go from | Behind the front line, windy | Calm |"); say("|---|---|---|---|---|")
    mi = lambda v: "can't" if v is None else "%.1f mi" % v
    for lab, c, top in (("A whole mile of row, hearing 400 ft", Case("heavy", sun=True), False), ("  same", Case("heavy", sun=True, high=False), False),
                        ("  same, fibers to the rear", Case("heavy", sun=True, link="rear"), False), ("Hearing 656 ft", Case("heavy", sun=True, hear=656), False),
                        ("Hearing 200 ft", Case("heavy", sun=True, hear=200), False), ("A top-up: a dart at every other point and one fiber", Case("heavy", sun=True), True)):
        w, q = reach(c, WIND, GUST, top), reach(c, 0.0, 0.0, top)
        say("| %s | %.0f lb | %d ft | %s | %s |" % (lab, w[1] / G_LB, c.release, mi(w[0]), mi(q[0])))
    say(); say("## Sums to check by hand"); say()
    say("- The same three-dart flight uses %.0f%% of a pack in lay_model.py and %.0f%% here." % tuple(100 * v for v in check_quad()))
    for lab, c in (("Today's parts", Case("rides", sun=True)), ("Bulk parts, two cells and eight panels", Case("rides", sun=True, kit="bulk", sets=2))):
        r = run(c, runs, seed)
        say("- %s. First lay: %d points x %d darts / %.2f upright = %.0f darts, %.1f lb, plus 2 fibers at $%.0f." % (lab, len(c.sites), c.m, c.p_land, len(c.sites) * c.m / c.p_land, len(c.sites) * c.m / c.p_land * c.g / G_LB, c.tip_usd))
        say("- A dart: %.1f oz, $%.2f. A year: (%.1f darts x $%.2f + %.2f fibers x $%.0f) / %.2f that arrive = $%.0f; %.2f drones x $%d + %.1f flights x $%.2f = $%.0f; robots lost, by weight, $%.0f; home box $%.0f; total $%.0f." % (
            c.g / G_OZ, c.usd, r["darts"], c.usd, r["tips"], c.tip_usd, 1 - c.p_robot, r["goods"], r["lost"], c.craft_usd, r["flights"], c.craft.wear, r["craft"], r["freight"], c.kit["box"], r["usd"]))
    if dry: return
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "forward-zone.md")
    open(p + ".new", "w", encoding="utf-8").write("\n".join(md) + "\n"); os.replace(p + ".new", p)


if __name__ == "__main__":
    main(sys.argv[1:])
