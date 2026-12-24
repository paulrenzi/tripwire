"""Score three detectors on real recordings: today's firmware rule, a harmonic comb, and a very small neural net.

Drones: 48 minutes of 5 in and 7 in FPVs (Ralf Saarmets, CC BY 4.0). Not drones: the same set's wind, cars, trimmers and
leaf blowers, Batear's rural nights (MIT) and ESC-50's 2,000 clips of 50 everyday sounds (CC BY-NC: fine for this test,
but a net trained on them may not ship). Every sound, drone or not, is laid over the same outdoor backgrounds, so the net
can't cheat by learning the background. Training and test never share a recording, an airframe size or a background.
   python -I real_audio.py <folder of 16 kHz mono int16 .npy> [fpv5|fpv7 = which FPVs to TRAIN on]
"""
import sys, csv, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import minimize
from detector_sim import batear, dba, FS, N, BIN, W

HOP, AVG, STEP = 512, 31, 15                      # 1 s of spectra, looked at twice a second
EDGES = np.unique(np.round(np.geomspace(150, 7600, 33) / BIN).astype(int))
F0 = np.arange(int(120 / BIN * 4), int(900 / BIN * 4) + 1) / 4.0
COMB = np.array([[min(int(round(h * k)), 512) for h in range(1, 9)] for k in F0]); COMB_OK = np.array([[h * k < 500 for h in range(1, 9)] for k in F0])


def windows(x):
    """One row of features per 1 s look, every half second. All of it is one FFT stream plus sums: fits an nRF52840."""
    n = (len(x) - N) // HOP
    if n < AVG: return np.zeros((0, 2 * (len(EDGES) - 1) + 3))
    P = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, N)[::HOP][:n] * W, axis=1)) ** 2 + 1e-12
    c = np.concatenate([np.zeros((1, 513)), np.cumsum(P, 0)]); s = np.arange(0, n - AVG + 1, STEP)
    L = 10 * np.log10((c[s + AVG] - c[s]) / AVG + 1e-12)
    pad = np.pad(L, ((0, 0), (20, 20)), mode="edge"); R = np.clip(L - np.median(np.lib.stride_tricks.sliding_window_view(pad, 41, axis=1), axis=2), -3, 12)
    comb = (R[:, COMB] * COMB_OK).sum(2) / COMB_OK.sum(1); best = comb.argmax(1)
    band = np.stack([L[:, a:b].mean(1) for a, b in zip(EDGES[:-1], EDGES[1:])], 1); band -= band.mean(1, keepdims=True)
    peak = np.stack([R[:, a:b].max(1) for a, b in zip(EDGES[:-1], EDGES[1:])], 1)
    wob = np.abs(np.diff(F0[best], prepend=F0[best[:1]])) / F0[best]
    return np.column_stack([band, peak, comb.max(1), np.log2(F0[best]), np.minimum(wob, .5)])


def raw(p): return np.load(p).astype(np.float32) / 32768.


def pieces(x, sec=6):
    """6 s pieces from the louder half of a recording: the drone (or the machine) is actually there."""
    n = sec * FS; x = np.resize(x, max(n, len(x))); p = [x[i:i + n] for i in range(0, len(x) - n + 1, n)]
    lv = np.array([dba(q + 1e-6) for q in p]); return [q for q, l in zip(p, lv) if l >= np.median(lv)]


def over(q, bg, rng, snr):
    """A sound laid over an outdoor background, `snr` dBA louder than it."""
    b = bg[rng.integers(len(bg))]; b = np.resize(b, max(len(b), len(q))); i = rng.integers(0, len(b) - len(q) + 1); b = b[i:i + len(q)] + 1e-5 * rng.standard_normal(len(q))
    y = b + q * 10 ** ((dba(b) + snr - dba(q + 1e-6)) / 20); return y / (np.abs(y).max() + 1e-9) * .5


def job(a):
    """(name, [(snr, features, stock firmware alarmed?)])"""
    p, bg, snrs, seed, stock, cap = a; rng = np.random.default_rng(seed); B = [raw(b) for b in bg]; out = []
    if snrs is None:                                                       # a background on its own
        x = raw(p); return p, [(None, windows(x[i:i + 6 * FS] + 1e-5 * rng.standard_normal(6 * FS)), stock and batear(x[i:i + 6 * FS] + 1e-5) is not None) for i in range(0, len(x) - 6 * FS + 1, 6 * FS)]
    for q in pieces(raw(p))[:cap]:
        for snr in snrs: y = over(q, B, rng, snr); out.append((snr, windows(y), stock and batear(y) is not None))
    return p, out


def fit(X, y, w, hidden=12, reg=2e-3, seed=0):
    """One hidden layer of 12: about 800 weights, under 1 kB on the chip."""
    mu, sd = X.mean(0), X.std(0) + 1e-6; Z = (X - mu) / sd; n, d = Z.shape; rng = np.random.default_rng(seed); cut = d * hidden
    def f(t):
        A = t[:cut].reshape(d, hidden); b = t[cut:cut + hidden]; v = t[cut + hidden:-1]; H = np.tanh(Z @ A + b); s = H @ v + t[-1]
        g = w * (1 / (1 + np.exp(-s)) - y); gH = (g[:, None] * v) * (1 - H * H)
        return (w * (np.logaddexp(0, s) - y * s)).sum() + reg * (A ** 2).sum() + reg * (v ** 2).sum(), np.r_[(Z.T @ gH + 2 * reg * A).ravel(), gH.sum(0), H.T @ g + 2 * reg * v, g.sum()]
    t = minimize(f, rng.normal(0, .15, cut + 2 * hidden + 1), jac=True, method="L-BFGS-B", options=dict(maxiter=250)).x
    A, b, v = t[:cut].reshape(d, hidden), t[cut:cut + hidden], t[cut + hidden:-1]
    return lambda M: np.tanh((M - mu) / sd @ A + b) @ v + t[-1]


def hold(s, k=5):
    """The score is averaged over 3 s (5 looks), so one odd half second can't set it off."""
    return np.convolve(s, np.ones(k) / k, "valid").max() if len(s) >= k else -99.


if __name__ == "__main__":
    D = Path(sys.argv[1]); tr = sys.argv[2] if len(sys.argv) > 2 else "fpv5"; te = "fpv7" if tr == "fpv5" else "fpv5"
    A = sorted(D.glob("*.npy")); fold = lambda p: int(p.name.split("__")[-1][0]); has = lambda *k: [p for p in A if any(q in p.name for q in k)]
    esc = [p for p in A if p.name.startswith("esc")]; bg = has("ambient", "wind_1", "car_1"); mach = has("trimmer", "leafblower")
    btr, bte = bg[::2], bg[1::2]; mtr, mte = mach[::2], mach[1::2]; etr, ete = [p for p in esc if fold(p) <= 3], [p for p in esc if fold(p) > 3]
    SN = (-15, -10, -5, 0, 5, 10, 20); NS = (0, 10, 20)
    J = dict(ptr=[(p, btr, (-6, 0, 6, 15), i, False, 14) for i, p in enumerate(has("__" + tr))], ntr=[(p, btr, (0, 15), 500 + i, False, 14) for i, p in enumerate(etr + mtr)], qtr=[(p, btr, None, 1, False, 0) for p in btr],
             pte=[(p, bte, SN, 9000 + i, True, 14) for i, p in enumerate(has("__" + te))], nte=[(p, bte, NS, 7000 + i, True, 14) for i, p in enumerate(ete + mte)], qte=[(p, bte, None, 2, True, 0) for p in bte])
    with ProcessPoolExecutor(8) as ex: R = {k: list(ex.map(job, v, chunksize=1 if len(v) < 60 else 12)) for k, v in J.items()}
    st = lambda k: np.concatenate([w for _, o in R[k] for _, w, _ in o]); P, Nn, Q = st("ptr"), st("ntr"), st("qtr")
    X = np.concatenate([P, Nn, Q]); y = np.r_[np.ones(len(P)), np.zeros(len(Nn) + len(Q))]; w = np.r_[np.full(len(P), .5 / len(P)), np.full(len(Nn), .35 / len(Nn)), np.full(len(Q), .15 / len(Q))]
    nets = [fit(X, y, w, seed=s) for s in range(3)]; net = lambda M: np.mean([n(M) for n in nets], 0)
    names = {r["filename"]: r["category"] for r in csv.DictReader(open(D.parent / "esc/ESC-50-master/meta/esc50.csv"))}
    kind = lambda p: names.get(p.name[5:-4], p.name.split("__")[-1].split(".")[0].rstrip("_0123456789"))
    qh = sum(len(o) for _, o in R["qte"]) * 6 / 3600; nn = sum(len(o) for _, o in R["nte"])
    print(f"TRAINED on {tr} and folds 1-3, TESTED on {te}, folds 4-5, other machines and other backgrounds ({qh*60:.0f} min of plain outdoors, {nn} pieces of other sounds)")
    print(" " * 34 + "plain outdoors | other sounds | FPV caught in a 6 s pass, by FPV level minus background (dBA)"); print(" " * 34 + "false alarms/h | set it off   |" + "".join(f"{s:+6d}" for s in SN))
    def show(lab, hit):
        q = sum(hit(w, s) for _, o in R["qte"] for _, w, s in o); bad = [kind(p) for p, o in R["nte"] for _, w, s in o if hit(w, s)]
        print(f"{lab:34s}{q/qh:10.1f}     |{len(bad)/nn:9.1%}     |" + "".join(f"{np.mean([hit(w, s) for _, o in R['pte'] for r, w, s in o if r == z]):6.0%}" for z in SN), flush=True); return bad
    show("today's firmware", lambda w, s: s)
    for lab, sc in (("comb alone", lambda M: M[:, -3]), ("small net", net)):
        a = np.sort([hold(sc(w)) for k in ("ntr", "qtr") for _, o in R[k] for _, w, _ in o])[::-1]
        for frac in (.05, .02, .005):
            thr = a[int(frac * len(a))]; bad = show(f"{lab}, set to {frac:.1%} in training", lambda w, s: hold(sc(w)) > thr)
        u, c = np.unique(bad, return_counts=True); print("      what still sets it off:", ", ".join(f"{b} {a}" for a, b in sorted(zip(c.tolist(), u.tolist()), reverse=True)[:8]) or "nothing")
