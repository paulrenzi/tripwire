"""What happens to the dart if a heavy drone lets go of it from 130-260 ft instead of 23-40 ft?

Uses dart_sizing.py's fall and its landing-load sum. Then adds a drag cloth on the tail: a small cloth disc
that holds the fall to the speed the printed body was sized for, from any height.
Uncalibrated: compare the rows, don't quote them as measured.   python high_drop.py
"""
import numpy as np
import dart_sizing as ds

FT, MPH = .3048, 2.237
STOPS = ((.099, "soft"), (.03, "hard"), (.01, "frozen"))
CD_CLOTH = .8          # flat cloth disc held at its edge ASSUME


def margin(D, name, v, stop):
    """Strength over load for the printed body at impact speed v, m/s: dart_sizing's sum at 15 degrees tilt."""
    kit = ds.SHEET["kits"][name]["parts"]; ri = 12.9e-3; th = np.radians(15); worst = 0
    g = v * v / 2 / stop / 9.81
    for z in np.arange(.034, .245, .005):
        up = [(q["grams"] / 1e3, q["z"] / 1e3) for q in kit if q["z"] / 1e3 > z and not q["name"].startswith("cell")]
        cells = [q for q in kit if q["name"].startswith("cell")]
        ro = 14.1e-3 + 1.4e-3 * max(0, (.140 - z) / .137); Z = np.pi / 4 * (ro**4 - ri**4) / ro; A = np.pi * (ro**2 - ri**2)
        m = sum(a for a, _ in up); bend = sum(a * (b - z) for a, b in up) + sum(q["grams"] / 1e3 * max(0, q["z"] / 1e3 - z) for q in cells)
        worst = max(worst, g * 9.81 * (m * np.cos(th) / A + bend * np.sin(th) / Z) / 6895)
    return 3600 / worst


def cloth_fall(M, area, h, mph, dt=2e-3):
    """Fall under the cloth: speed at the ground, seconds, and sideways drift with the wind, all in metres."""
    z, vz, x, vx, t = h, 0., 0., 0., 0.
    while z > 0:
        w = mph * .44704 * (max(z, .3) / h) ** .2; ux = vx - w; V = np.hypot(ux, vz); k = .5 * 1.225 * CD_CLOTH * area * V / M
        vx -= dt * k * ux; vz -= dt * (9.81 + k * vz); x += dt * vx; z += dt * vz; t += dt
    return -vz, t, x


if __name__ == "__main__":
    print("release ft | speed mph | seconds | strength margin: soft, hard, frozen ground   (no cloth, no wind)")
    for name in ("dart", "dart, two cells"):
        D = ds.kit(name)
        for ft in (33, 60, 130, 200, 262):
            v = ds.fall(D, ft * FT, 0, 0)[1] / MPH
            print(f"  {name:16s}{ft:4d}   {v*MPH:4.0f}          " + "   ".join(f"{margin(D, name, v, s):4.1f}x {n}" for s, n in STOPS))
        v0 = ds.fall(D, 33 * FT, 0, 0)[1] / MPH
        area = 2 * D["M"] * 9.81 / (1.225 * CD_CLOTH * v0 ** 2); dia = 2 * np.sqrt(area / np.pi) / .0254
        print(f"  {name}: a {dia:.1f} in cloth disc holds it to {v0*MPH:.0f} mph, the 33 ft drop's speed")
        for want in (v0 * .7,):
            a2 = 2 * D["M"] * 9.81 / (1.225 * CD_CLOTH * want ** 2)
            print(f"     a {2*np.sqrt(a2/np.pi)/.0254:.1f} in disc holds it to {want*MPH:.0f} mph: margins " + ", ".join(f"{margin(D, name, want, s):.1f}x {n}" for s, n in STOPS))
        for ft in (130, 262):
            for mph in (5, 10, 15):
                v, t, x = cloth_fall(D["M"], area, ft * FT, mph); print(f"     with the {dia:.1f} in cloth from {ft} ft in a {mph} mph wind: lands at {v*MPH:.0f} mph after {t:.1f} s, {x/FT:.0f} ft downwind")
