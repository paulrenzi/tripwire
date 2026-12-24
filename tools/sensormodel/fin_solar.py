"""Could a DROPPED dart live on the sun? Nobody can aim it, so four small upright panels, one on each side.

Same sunlight, weather, charger and cell rules as solar_sim.py. The dart lands facing any way, so every
winter is run at four headings and the WORST one is reported. Upright panels shed snow, but a dart stands
13 in tall: snow deeper than 8 in covers them.
The panels aren't drawn, bought or fitted to the fin cap yet: PANEL_MA is a catalogue size ASSUME.
Uncalibrated.   python fin_solar.py [cache folder]
"""
import numpy as np
import solar_sim as ss

PANEL_MA = 30.0        # one 1.2 x 2.1 in, 5 V, 30 mA epoxy panel on each of four sides ASSUME
BURIED_CM = 20.0       # snow this deep covers the panels, 8 in ASSUME
LOADS = ((3.8, "3.8 mA (data sheets)"), (5.6, "5.6 mA (half as much again)"))


def upright(lat, lon, t, a, face):
    """Sunlight on an upright panel facing `face` degrees west of south, W/m2."""
    day = (t - t.astype("datetime64[Y]")).astype("timedelta64[h]").astype(float) / 24 + 0.02
    dec = np.radians(23.45) * np.sin(2 * np.pi * (284 + day) / 365); B = 2 * np.pi * (day - 81) / 364
    eot = (9.87 * np.sin(2 * B) - 7.53 * np.cos(B) - 1.5 * np.sin(B)) / 60
    h = np.radians(15 * ((t - t.astype("datetime64[D]")).astype("timedelta64[h]").astype(float) + .5 + lon / 15 + eot - 12))
    L, g = np.radians(lat), np.radians(face)
    up = np.sin(dec) * np.sin(L) + np.cos(dec) * np.cos(L) * np.cos(h)
    cos = -np.sin(dec) * np.cos(L) * np.cos(g) + np.cos(dec) * np.sin(L) * np.cos(g) * np.cos(h) + np.cos(dec) * np.sin(g) * np.sin(h)
    beam = np.where((a["ALLSKY_SFC_SW_DWN"] > 0) & (up > 0), a["ALLSKY_SFC_SW_DNI"] * np.maximum(cos, 0), 0)
    return beam + a["ALLSKY_SFC_SW_DIFF"] / 2 + a["ALLSKY_SFC_SW_DWN"] * .1


def current(site, turn, light):
    lat, lon, t, a, snow = ss.DATA[site]
    G = sum(upright(lat, lon, t, a, turn + f) for f in (0, 90, 180, 270)) * light
    G = np.where(snow > BURIED_CM, 0, G)
    I = PANEL_MA * G / 1000 * ss.DIRT
    return np.where(I > ss.CHARGER, I - ss.CHARGER, 0)


def winters(site, load_mA, cells, turn, light):
    lat, lon, t, a, snow = ss.DATA[site]; I = current(site, turn, light)
    cap = np.where(a["T2M"] < 0, 50., ss.LIMIT)
    full = ss.CELL * cells; q = full; use = np.minimum(I, load_mA); net = np.minimum(I - use, cap) - (load_mA - use)
    dead = np.zeros(len(t), bool); low = np.empty(len(t))
    for i, n in enumerate(net):
        q = min(full, q + n)
        if q <= 0: q = 0.; dead[i] = True
        low[i] = q
    yr = t.astype("datetime64[Y]").astype(int) + 1970; mo = t.astype("datetime64[M]").astype(int) % 12 + 1
    return [(dead[m].sum() / 24, low[m].min() / full) for y in range(2012, 2023) for m in [((yr == y) & (mo >= 10)) | ((yr == y + 1) & (mo <= 4))]]


if __name__ == "__main__":
    TURNS = (0, 22.5, 45, 67.5)
    # check: an upright panel facing south must match solar_sim's own panel at 90 degrees tilt
    for s in ss.SITES:
        lat, lon, t, a, _ = ss.DATA[s]; b, k = ss.on_panel(lat, lon, t, a, 90)
        x, y = float((b + k).mean()), float(upright(lat, lon, t, a, 0).mean()); assert abs(x - y) < .02 * x, (s, x, y)
    print("average charge a day from the four panels together, mAh (the dart uses 91 at 3.8 mA, 134 at 5.6 mA)")
    for s in ss.SITES:
        mo = ss.DATA[s][2].astype("datetime64[M]").astype(int) % 12 + 1; g = np.mean([current(s, u, 1) for u in TURNS], 0)
        print(f"  {s:16s} " + "  ".join(f"{n} {g[mo==i].mean()*24:4.0f}" for i, n in ((10, "Oct"), (11, "Nov"), (12, "Dec"), (1, "Jan"), (2, "Feb"), (3, "Mar"), (6, "Jun"))))
    print("\nwinters of 11 with any dead hour | days dead in the worst winter | lowest charge; the worst of four headings")
    for s in ss.SITES:
        for load, lab in LOADS:
            for cells in (1, 2):
                c = []
                for light in (1, .5, .25):
                    r = [winters(s, load, cells, u, light) for u in TURNS]
                    c.append("%2d | %3.0f | %3.0f%%" % (max(sum(x[0] > 0 for x in w) for w in r), max(x[0] for w in r for x in w), 100 * min(x[1] for w in r for x in w)))
                print(f"  {s:16s} {lab:28s} {cells} cell{'s' if cells > 1 else ' '}  open {c[0]}   half shade {c[1]}   3/4 shade {c[2]}", flush=True)
