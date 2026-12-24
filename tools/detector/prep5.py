"""Three more sets -> 16 kHz mono int16 .npy in npy4/, read straight from the zips so nothing large is unpacked.
   prep5.py <tw-audio> fraun     Zenodo 17525811: mic 1 of 8 (made 50 times louder, it was recorded very quietly), plus <name>.dist.npy = distance in feet every half second
   prep5.py <tw-audio> elec      Zenodo 21935566 Electric: roadside 8-mic units; mics 1 and 5 only, the rest are near-copies
   prep5.py <tw-audio> uav       Zenodo 21935566 Uav: Tel Nof departures and landings, cut by the labels in the zip
Name: <set>__<session or device>__<kind>__<n>.npy   A guard of 3 s is left out either side of every labelled flight."""
import sys, re, io, wave, zipfile, subprocess, numpy as np
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
FS = 16000


def pcm(b):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", str(FS), "-f", "s16le", "-"], input=b, capture_output=True)
    if not r.stdout: raise RuntimeError(r.stderr.decode("utf-8", "replace")[:200])
    return np.frombuffer(r.stdout, np.int16)


def save(o, name, x):
    if len(x) >= FS // 2: np.save(o / (name + ".npy"), x)


def split(o, stem, x, flights, skip=()):
    """Cut one recording at its labelled flights; the rest, less a guard, is background."""
    n = len(x); keep = np.ones(n, bool); T = 0
    for k, (a, b) in enumerate(flights): save(o, f"{stem}__drone__{k}", x[int(a * FS):int(b * FS)]); T += min(b, n / FS) - a
    for a, b in list(flights) + list(skip): keep[max(0, int((a - 3) * FS)):int((b + 3) * FS)] = False
    e = np.flatnonzero(np.diff(np.r_[False, keep, False].astype(np.int8))); B = 0
    for k, (a, b) in enumerate(zip(e[::2], e[1::2])): save(o, f"{stem}__background__{k}", x[a:b]); B += (b - a) / FS
    return f"{stem}: {n / FS:.0f} s in, drone {T:.0f} s, background {B:.0f} s"


def fraun(a):
    from scipy.signal import resample_poly
    zp, o, d = a; z = zipfile.ZipFile(zp); w = next(n for n in z.namelist() if n.startswith(d) and n.endswith(".wav")); h = wave.open(io.BytesIO(z.read(w)), "rb"); assert (h.getframerate(), h.getnchannels(), h.getsampwidth()) == (48000, 8, 2), w
    x = np.frombuffer(h.readframes(h.getnframes()), np.int16).reshape(-1, 8)[:, 0].astype(np.float32); y = resample_poly(x, 1, 3) * 50; clip = np.mean(np.abs(y) > 32767); y = np.clip(y, -32768, 32767).astype(np.int16)
    g = np.genfromtxt(io.BytesIO(z.read(d + "DOATruePos.csv")), delimiter=",", skip_header=1, usecols=(0, 1, 2, 3)); r = np.linalg.norm(g[:, 1:], axis=1) / .3048; t = np.arange(0, len(y) / FS, .5)
    m = re.search(r"T(\d\d)-(\d\d)-\d\d.*(Phantom4|Mavic|Align).?(static|linear|random).*_(\d+)_(\d+)/$", d); n = f"fraun__{m[3]}-{m[4]}-{m[1]}{m[2]}__drone__{int(m[5])}-{int(m[6]):02d}"
    np.save(o / (n + ".npy"), y); np.save(o / (n + ".dist.npy"), np.interp(t, g[:, 0], r).astype(np.float32)); return n, len(y) / FS, r.min(), np.median(r), r.max(), clip


# Folder, flights with no siren over them, and labelled stretches left out: air-raid sirens sound through most of these recordings, and the
# labels in the zip count them as drone. 896a shows no drone lines at all. What isn't a flight is kept as "background", sirens included.
ELEC = {"896a": ("כביש 4- 3.3 896 גילוי/", [], [(100, 115)]), "896b": ("כביש 4- 896 2 גילויים/", [(122.5, 147)], [(20, 31), (120, 150)]), "879": ("כביש 4- 879 גילוי/", [(124.5, 147)], [(119, 155)]), "773": ("כביש 4- 773 2 גילויים/", [(122, 130)], [(20, 28), (91, 130)]),
        "164": ("כביש 899 - 164 עם גילוי/", [(173, 207)], []), "485": ("כביש 90 485/", [], []), "782": ("כביש 90 782/", [], []), "880": ("כביש 899 880/", [], [])}


def elec(a):
    zp, o, k, ch = a; z = zipfile.ZipFile(zp); d, fl, sk = ELEC[k]
    n = [n for n in z.namelist() if d in n and "labeled_data" not in n and "Segmented" not in n and n.endswith(f"_ch{ch}_concat.wav")]; assert len(n) == 1, (k, ch, n)
    return n[0].rsplit("/", 1)[1] + "  " + split(o, f"elec__{k}-ch{ch}", pcm(z.read(n[0])), fl, sk)


def uav(a):
    zp, o, n = a; z = zipfile.ZipFile(zp); b = n.rsplit("/", 1)[1]
    if "Redmi Note 5" in n:
        L = [r.split() for r in z.read(n[:-3] + "txt").decode("utf-8-sig").splitlines() if r.strip()]; return n + "  " + split(o, "telnof__RedmiNote5-dep0905", pcm(z.read(n)), [(float(r[0]), float(r[1])) for r in L if r[2] == "uav"])
    if "/SegmentedAudio/" in n:
        kind = "drone" if "/uav_segments/" in n else "background"; stem = re.sub(r"\W+", "", re.sub(r"_(uav|background)_.*", "", b), flags=re.A) or "x"; x = pcm(z.read(n)); save(o, f"telnof__seg-{stem}__{kind}__{re.sub(r'[^0-9]', '', re.split('_(?:uav|background)_', b)[1])}", x); return f"{n}  {kind} {len(x) / FS:.0f} s"
    if "/labeled_data/uav/" in n: x = pcm(z.read(n)); dev = "GalaxyJ5-land0905" if "Galaxy" in b else "Redmi12-land1305"; save(o, f"telnof__{dev}__drone__{re.search(r'(\d+)\.wav$', b)[1]}", x); return None


if __name__ == "__main__":
    R, who = Path(sys.argv[1]), sys.argv[2]; o = R / "npy4"; o.mkdir(exist_ok=True); Z = {"fraun": R / "new/fraun_full/MicArrayData30s.zip", "elec": R / "new/field2/Electric.zip", "uav": R / "new/field2/Uav.zip"}[who]; N = zipfile.ZipFile(Z).namelist()
    with ProcessPoolExecutor({"fraun": 8, "elec": 6, "uav": 4}[who]) as ex:
        if who == "fraun":
            D = sorted({n[:-len("DOATruePos.csv")] for n in N if n.endswith("DOATruePos.csv") and not n.startswith("__MACOSX")}); F = {}
            for n, s, a, m, b, c in ex.map(fraun, [(Z, o, d) for d in D], chunksize=4): F.setdefault(n.split("__")[1], []).append((s, a, m, b, c))
            for k, v in F.items(): v = np.array(v); print(f"{k}: {len(v)} pieces, {v[:, 0].sum() / 60:.1f} min, {v[:, 1].min():.0f} to {v[:, 3].max():.0f} ft, middle {np.median(v[:, 2]):.0f} ft, clipped {v[:, 4].mean():.5%}")
        elif who == "elec": print(*ex.map(elec, [(Z, o, k, c) for k in ELEC for c in (1, 5)]), sep="\n")
        else: print(*[r for r in ex.map(uav, [(Z, o, n) for n in N if n.lower().endswith(".wav") and "ProcessedAudio" not in n]) if r], sep="\n")
