"""Will a small panel carry a listener through the winter? Hour by hour, 2012-2023, real sunlight and weather.

Sunlight, air temperature and snow depth: NASA POWER hourly and daily records (power.larc.nasa.gov, no key),
fetched once into a cache folder. The panel goes straight on the board's 5 V pin, so what counts is CURRENT:
the board's charger is linear and passes the panel's current to the cell.
Uncalibrated: panel, dirt and board draw are data-sheet or assumed numbers.   python solar_sim.py [cache folder]
"""
import json, sys, tempfile, urllib.request
from pathlib import Path
import numpy as np

CACHE = Path(sys.argv[1] if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "tw-sun"); CACHE.mkdir(exist_ok=True)
SITES = {"eastern Ukraine": ("ua", 48.0, 37.8), "Pennsylvania": ("pa", 40.0, -77.0)}
API = "https://power.larc.nasa.gov/api/temporal/%s/point?parameters=%s&community=RE&longitude=%s&latitude=%s&start=%s&end=%s&format=JSON%s"

DIRT = 0.85            # dust, dew, ageing ASSUME
CHARGER = 1.0          # mA the charger itself takes while the panel is lit (data sheet 0.75 typical)
LIMIT = 100.0          # mA, the board's faster charge setting; 50 is the slower one
CELL = 3500 * .80      # one 3,500 mAh cell, 20% off for cold and cut-off


def get(name, url):
    f = CACHE / name
    if not f.exists(): f.write_bytes(urllib.request.urlopen(url, timeout=280).read())
    return json.loads(f.read_text())["properties"]["parameter"]


def load(site):
    tag, lat, lon = SITES[site]; P = {}
    for y in (2012, 2015, 2018, 2021):
        d = get(f"{tag}_{y}.json", API % ("hourly", "ALLSKY_SFC_SW_DWN,ALLSKY_SFC_SW_DNI,ALLSKY_SFC_SW_DIFF,T2M", lon, lat, f"{y}0101", f"{y+2}1231", "&time-standard=UTC"))
        for k, v in d.items(): P.setdefault(k, {}).update(v)
    s = get(f"snow_{tag}.json", API % ("daily", "SNODP,T2M_MIN", lon, lat, "20120101", "20231231", ""))["SNODP"]
    keys = sorted(P["T2M"]); a = {k: np.array([P[k][t] for t in keys]) for k in P}
    for k in a: a[k] = np.where(a[k] < -900, 0 if k != "T2M" else 5., a[k])
    t = np.array([np.datetime64(f"{k[:4]}-{k[4:6]}-{k[6:8]}T{k[8:]}") for k in keys])
    snow = np.array([max(0., s.get(k[:8], 0.)) for k in keys])
    return lat, lon, t, a, snow


def on_panel(lat, lon, t, a, tilt):
    """Sunlight on a panel facing the equator, W/m2: beam + even sky + ground bounce."""
    day = (t - t.astype("datetime64[Y]")).astype("timedelta64[h]").astype(float) / 24 + 0.02
    dec = np.radians(23.45) * np.sin(2 * np.pi * (284 + day) / 365); B = 2 * np.pi * (day - 81) / 364
    eot = (9.87 * np.sin(2 * B) - 7.53 * np.cos(B) - 1.5 * np.sin(B)) / 60
    h = np.radians(15 * ((t - t.astype("datetime64[D]")).astype("timedelta64[h]").astype(float) + .5 + lon / 15 + eot - 12))
    L, b = np.radians(lat), np.radians(tilt)
    cos = np.sin(dec) * np.sin(L - b) + np.cos(dec) * np.cos(L - b) * np.cos(h)
    beam = np.where(a["ALLSKY_SFC_SW_DWN"] > 0, a["ALLSKY_SFC_SW_DNI"] * np.maximum(cos, 0), 0)
    return beam, a["ALLSKY_SFC_SW_DIFF"] * (1 + np.cos(b)) / 2 + a["ALLSKY_SFC_SW_DWN"] * .2 * (1 - np.cos(b)) / 2


def run(site, panel_mA, load_mA, cells, tilt, light=1.0, cold="slow"):
    """cold: 'stop' = no charging below 32 F, 'slow' = at most 50 mA below 32 F. Returns per winter: hours dead, lowest charge."""
    lat, lon, t, a, snow = DATA[site]; beam, sky = on_panel(lat, lon, t, a, tilt)
    G = (beam + sky) * light
    rise = np.maximum(0, snow - np.concatenate([np.zeros(24), snow[:-24]]))          # a day of fresh snow blinds a steep panel
    G = np.where((snow > 1.5) if tilt < 30 else (rise > 1.5), G * .1, G)
    I = panel_mA * G / 1000 * DIRT; I = np.where(I > CHARGER, I - CHARGER, 0)
    T = a["T2M"]; cap = np.where(T < 0, 0. if cold == "stop" else 50., LIMIT)
    full = CELL * cells; q = full; dead = np.zeros(len(t), bool); low = np.empty(len(t))
    use = np.minimum(I, load_mA); spare = np.minimum(I - use, cap); net = spare - (load_mA - use)
    for i, n in enumerate(net):
        q = min(full, q + n)
        if q <= 0: q = 0.; dead[i] = True
        low[i] = q
    yr = t.astype("datetime64[Y]").astype(int) + 1970; mo = t.astype("datetime64[M]").astype(int) % 12 + 1
    out = []
    for y in range(2012, 2023):
        m = ((yr == y) & (mo >= 10)) | ((yr == y + 1) & (mo <= 4)); out.append((dead[m].sum() / 24, low[m].min() / full))
    return out


DATA = {s: load(s) for s in SITES}
if __name__ == "__main__":
    print("average daily current from a 100 mA panel, mAh a day (panel aimed at the noon sun's side)")
    for s in SITES:
        lat, lon, t, a, _ = DATA[s]; mo = t.astype("datetime64[M]").astype(int) % 12 + 1
        for tilt in (0, 60, 90):
            b, k = on_panel(lat, lon, t, a, tilt); g = (b + k) / 1000 * DIRT * 100
            print(f"  {s:16s} tilt {tilt:2d}: " + "  ".join(f"{n} {g[mo==i].mean()*24:4.0f}" for i, n in ((10, "Oct"), (11, "Nov"), (12, "Dec"), (1, "Jan"), (2, "Feb"), (3, "Mar"), (6, "Jun"))))
    print("\nwinters (of 11, 2012-13 to 2022-23) with ANY dead hour | days dead in the worst winter | lowest charge in the worst winter")
    for s in SITES:
        for load_mA, lab in ((3.8, "new board, always listening"), (5.6, "same, drawing half as much again")):
            print(f"\n{s}, {lab} ({load_mA} mA)")
            for tilt in (0, 60):
                for panel in (60, 100):
                    for cold in ("slow", "stop"):
                        c = []
                        for light in (1, .5, .25, .1):
                            r = run(s, panel, load_mA, 1, tilt, light, cold); c.append(f"{sum(x[0]>0 for x in r):2d} | {max(x[0] for x in r):4.0f} | {min(x[1] for x in r):4.0%}")
                        print(f"  tilt {tilt:2d} panel {panel:3d} mA, below 32 F {cold:4s}:  open {c[0]}   half shade {c[1]}   3/4 shade {c[2]}   9/10 shade {c[3]}", flush=True)
