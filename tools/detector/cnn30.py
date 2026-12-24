"""A small spectrogram net, sized for the nRF52840, trained on every drone we have except the ones being tested.

Input: 2 s of 125-4,100 Hz spectrum with the smooth background removed, so what's left is lines. Training makes each drone
sound like many: its pitch is shifted, its tone colour is changed, and it is laid at random levels over real outdoor sound.
   python -I -B cnn.py <tw-audio folder> <held-out set>      sets: see HOLD
"""
import sys, time, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from pathlib import Path
T = Path(sys.argv[1]); WHO = sys.argv[2]; STEPS = int(sys.argv[3]) if len(sys.argv) > 3 else 2500; dev = "cuda"; FS = 16000; W2 = 2 * FS; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 0; torch.manual_seed(SEED); rng = np.random.default_rng(SEED)
A = sorted((T / "npy").glob("*.npy")) + sorted((T / "npy2").glob("*.npy")); has = lambda *k: [p for p in A if any(q in p.name for q in k)]; A = [p for p in A if "zmore" not in p.name]
SRC = {"saar5": has("__fpv5"), "saar72": has("__fpv_72"), "saar73": has("__fpv_73"), "bat4": has("4inch"), "bat5": has("5inch"), "dji": has("djifpv"), "mavic": has("mavic-pro"), "mini4": has("mini-4-pro"), "mini3": has("mini3pro"), "m300": has("m300"), "typhoon": has("typhoon")}
F3 = sorted((T / "npy3").glob("*.npy")); fl = lambda s, k: [p for p in F3 if p.name.startswith(s + "__") and f"__{k}__" in p.name]; FIELD = ("feb10", "ariel", "may27")
for q in FIELD: SRC[q] = fl(q, "drone")
HOLD = {"feb10": ["feb10"], "ariel": ["ariel"], "may27": ["may27"], "field": list(FIELD), "oldset": ["saar5", "saar72", "saar73", "bat4", "bat5", "dji"], "saar5": ["saar5"], "saar72": ["saar72"], "saar73": ["saar73"], "bat4": ["bat4"], "bat5": ["bat5"], "dji": ["dji"], "all_saarmets": ["saar5", "saar72", "saar73"], "all_batear": ["bat4", "bat5", "mavic", "mini4"], "none": []}[WHO]
fold = lambda p: int(p.name.split("__")[-1][0]); esc = [p for p in A if p.name.startswith("esc")]; mach = has("trimmer", "leafblower"); fw = has("fireworks"); ny = has("ny__"); ALLNY = sorted((T / "npy2").glob("ny__*.npy"), key=lambda p: p.stem[-16:]); day = lambda p: p.stem[-16:-8]; DAYS = sorted({day(p) for p in ALLNY}); DR = DAYS[SEED % 2::2]; rest = DAYS[1 - SEED % 2::2]; DC = rest[SEED // 2 % 2::2]
nytr = [p for p in ALLNY if day(p) in DR]; nycal = [p for p in ALLNY if day(p) in DC]; nyte = [p for p in ALLNY if day(p) not in DR + DC]; assert len(nytr) + len(nycal) + len(nyte) == 30 and not set(map(day, nytr)) & set(map(day, nycal + nyte)); bg = has("ambient__rural", "wind_1", "car_1", "Wind_recording")
load = lambda p: np.load(p).astype(np.float32) / 32768.


def bank(files, sec=None):
    """Recordings end to end on the card, each brought to the same loudness."""
    xs = [];
    for p in files:
        x = load(p); x = np.resize(x, max(len(x), W2 * 2)); xs.append(torch.tensor(x / (x.std() + 1e-6)))
    return torch.cat(xs).to(dev)


win = torch.hann_window(1024, device=dev)


def feat(x):
    """[n, samples] -> [n, 1, 256, frames]: log spectrum minus its own local average, so level and tone colour drop out."""
    S = torch.stft(x, 1024, 512, window=win, center=False, return_complex=True).abs().square()[:, 8:264]; L = 10 * torch.log10(S + 1e-10); m = F.avg_pool1d(F.pad(L.transpose(1, 2), (16, 16), mode="replicate"), 33, 1).transpose(1, 2)
    return ((L - m).clamp(-6, 15) / 5)[:, None]


class Net(nn.Module):
    def __init__(s, c=(16, 24, 32, 48, 64)):
        super().__init__(); L = [nn.Conv2d(1, c[0], (7, 3), (2, 2), (3, 1), bias=False), nn.BatchNorm2d(c[0]), nn.ReLU()]
        for a, b, st in zip(c[:-1], c[1:], ((2, 1), (2, 2), (2, 1), (2, 2))): L += [nn.Conv2d(a, a, (5, 3), st, (2, 1), groups=a, bias=False), nn.BatchNorm2d(a), nn.ReLU(), nn.Conv2d(a, b, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU()]
        s.f = nn.Sequential(*L); s.d = nn.Dropout(.2); s.o = nn.Linear(c[-1] * 2, 1)
    def forward(s, x): h = s.f(x); return s.o(s.d(torch.cat([h.mean((2, 3)), h.amax((2, 3))], 1)))[:, 0]


def cut(b, n, warp=False):
    i = torch.randint(0, len(b) - 2 * W2, (n,), device=dev); r = torch.exp((torch.rand(n, device=dev) - .5) * 2 * np.log(1.5)) if warp else torch.ones(n, device=dev)
    t = torch.arange(W2, device=dev)[None] * r[:, None]; k = t.long(); f = t - k; k = k + i[:, None]; return b[k] * (1 - f) + b[k + 1] * f


def colour(x):
    """Random tone colour: another mic, another distance, another phone."""
    X = torch.fft.rfft(x); n = X.shape[1]; g = torch.randn(len(x), 1, 9, device=dev) * 5; g = F.interpolate(g, n, mode="linear", align_corners=True)[:, 0]; g = g - torch.rand(len(x), 1, device=dev) * 18 * torch.linspace(0, 1, n, device=dev)[None]
    return torch.fft.irfft(X * 10 ** (g / 20), W2)


rms = lambda x: x.std(1, keepdim=True) + 1e-6
FBG = [p for q in FIELD if q not in HOLD for p in fl(q, "background")]


@torch.no_grad()
def lines(x):
    """How line-like each 2 s window is (one per second): the 8 strongest steady lines above the local average."""
    x = torch.as_tensor(np.asarray(x), device=dev).float()
    if len(x) < W2: return np.zeros(1)
    y = x.unfold(0, W2, FS); y = y / (y.std(1, keepdim=True) + 1e-6); return torch.cat([feat(y[j:j + 256]).mean(3)[:, 0].topk(8, 1)[0].mean(1) for j in range(0, len(y), 256)]).cpu().numpy()


LT = np.percentile(np.concatenate([lines(load(p)) for q in FIELD for p in fl(q, "background")]), 90)
def heard(p):
    """Only the seconds of a labelled flight where the drone can be made out, so training isn't told that plain wind is a drone."""
    x = load(p); k = np.flatnonzero(lines(x) > LT); return np.concatenate([x[i * FS:i * FS + W2] for i in k]) if len(k) else x[:0]
def fbank(v):
    xs = [h / (h.std() + 1e-6) for h in map(heard, v) if len(h) >= W2]; return torch.tensor(np.resize(np.concatenate(xs), max(3 * W2, sum(map(len, xs))))).to(dev)
tr = {k: fbank(v) if k in FIELD else bank(v) for k, v in SRC.items() if k not in HOLD}; fpv = [k for k in tr if k in ("saar5", "saar72", "saar73", "bat4", "bat5", "dji") + FIELD]; oth = [k for k in tr if k not in fpv]
NYT = torch.tensor(np.concatenate([np.load(p, mmap_mode="r")[:] for p in nytr])).to(dev); BGT = bank(bg[::2] + FBG); OT = bank([p for p in esc if fold(p) <= 3] + mach[::2] * 4 + fw[::2] * 2)
def back(n):
    i = torch.randint(0, len(NYT) - W2, (n,), device=dev); a = NYT[i[:, None] + torch.arange(W2, device=dev)[None]].float() / 32768.; b = cut(BGT, n); a = a / rms(a); b = b / rms(b); return torch.where(torch.rand(n, 1, device=dev) < .65, a, b)
WIDE = float(sys.argv[5]) if len(sys.argv) > 5 else 1.; net = Net(tuple(int(8 * round(c * WIDE / 8)) for c in (16, 24, 32, 48, 64))).to(dev); opt = torch.optim.AdamW(net.parameters(), 3e-3, weight_decay=1e-3); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 6e-3, STEPS); t0 = time.time(); B = 384
for step in range(STEPS):
    np_ = B // 2; ks = [fpv[i] if u < .7 or not oth else oth[j] for u, i, j in zip(rng.random(12), rng.integers(len(fpv), size=12), rng.integers(max(len(oth), 1), size=12))]
    d = torch.cat([cut(tr[k], np_ // 12, True) for k in ks]); nn_ = B - len(d); o = cut(OT, nn_, True); o = torch.where(torch.rand(nn_, 1, device=dev) < .55, o, torch.zeros_like(o)); s = torch.cat([d, o]); s = colour(s); b = back(B); b = torch.where(torch.rand(B, 1, device=dev) < .5, b, colour(b)); b = b / rms(b)
    snr = torch.rand(B, 1, device=dev) * 33 - 13; x = b + s / rms(s) * 10 ** (snr / 20) * (s.abs().amax(1, keepdim=True) > 0); y = torch.cat([torch.ones(len(d), device=dev), torch.zeros(nn_, device=dev)])
    with torch.autocast("cuda", torch.float16): z = net(feat(x))
    loss = F.binary_cross_entropy_with_logits(z.float(), y); opt.zero_grad(); loss.backward(); opt.step(); sch.step()
net.eval(); par = sum(p.numel() for p in net.parameters())


@torch.no_grad()
def score(x):
    """Long sound -> one score each half second, averaged over 3 s."""
    x = np.asarray(x); x = np.resize(x, W2) if len(x) < W2 else x; x = torch.as_tensor(x, device=dev).float(); s = []
    for i in range(0, max(1, len(x) - W2 + 1), 3000 * 8000):
        y = x[i:i + 3000 * 8000 + W2 - 8000]
        if len(y) >= W2: y = y.unfold(0, W2, 8000); y = y / (y.std(1, keepdim=True) + 1e-6); y = y + 1e-4 * torch.randn_like(y); s += [net(feat(y[j:j + 256])) for j in range(0, len(y), 256)]
    s = torch.cat(s); return F.avg_pool1d(s[None, None], min(5, len(s)), 1)[0, 0].cpu().numpy()


events = lambda s, t: int(((s > t) & ~np.r_[False, s[:-1] > t]).sum())
sys.path.insert(0, str(T)); aw = None
def dba_t(x):
    f = torch.fft.rfftfreq(x.shape[-1], 1 / FS).to(dev); f2 = f.clamp(min=1) ** 2; g = 12194**2 * f2**2 / ((f2 + 20.6**2) * torch.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2)) * 1.2589; return torch.fft.irfft(torch.fft.rfft(x) * g, x.shape[-1]).std(-1, keepdim=True)
strn = [score(np.load(p)) for p in nycal]; ste = [score(np.load(p)) for p in nyte]; hrs = sum(len(s) for s in ste) / 7200
def pick(goal):                                                            # lowest line that gives at most `goal` alarms an hour on hours the net never trained on
    c = np.sort(np.concatenate(strn))[::-1]; h = sum(len(s) for s in strn) / 7200; best = c[0]
    for t in c[:: max(1, len(c) // 4000)][:1500]:
        if sum(events(s, t) for s in strn) / h > goal: break
        best = t
    return best
LINES = {"strict (0 in setting-up hours)": max(s.max() for s in strn) + .1, "loose (2 an hour in setting-up hours)": pick(2.)}
other = [score(load(p)).max() for p in [p for p in esc if fold(p) > 3] + mach[1::2] + fw[1::2]]; itd = [score(load(p)) for p in has("itu__drone")]; itb = [score(load(p)) for p in has("itu__background")]
BG = [torch.tensor(load(p)).to(dev) for p in bg[1::2]] + [torch.tensor(np.load(p, mmap_mode="r")[m * FS * 60:(m + 1) * FS * 60].astype(np.float32) / 32768.).to(dev) for p in nyte for m in (5, 25, 45)]; DIST = (0, 150, 300, 500, 800); LEAD = (30, 40, 50); G = {}
for k in [k for k in HOLD if (T / "cache" / f"pass_{k}.npy").exists()]:
    P = np.load(T / "cache" / f"pass_{k}.npy"); G[k] = {}
    for j, d in enumerate(DIST):
        for L in LEAD:
            o = []
            for q in P[:, j]:
                b = BG[rng.integers(len(BG))]; b = b.repeat(-(-(len(q) + 1) // len(b)) + 1); i = rng.integers(0, len(b) - len(q)); b = b[i:i + len(q)]; o.append(score((b / dba_t(b) + torch.tensor(q, device=dev) * 10 ** (L / 20)).cpu().numpy()).max())
            G[k][d, L] = np.array(o)
print(f"##### held out: {WHO}   ({par:,} weights, {time.time() - t0:.0f} s, outdoor hours {len(nytr)} train / {len(nycal)} to set the line / {len(nyte)} test, seed {SEED})")
for n, t in LINES.items():
    fa = [events(s, t) for s in ste]; print(f" {n}: false alarms on other days {sum(fa)} in {hrs:.1f} h {fa} | other sounds {np.mean(np.array(other) > t):.1%} | ITU real flights noticed {sum(s.max() > t for s in itd)}/{len(itd)}, {np.mean(np.concatenate(itd) > t):.0%} of the time, ITU background {np.mean(np.concatenate(itb) > t):.1%}")
    for k, g in G.items(): print(f"   {k:7s} lead 30/40/50 at " + "   ".join(f"{d} ft " + "/".join(f"{np.mean(g[d, L] > t):.0%}" for L in LEAD) for d in DIST) + f"   (n={len(P)})")
for q in [q for q in HOLD if q in FIELD]:                                # the real thing: whole flights at their real distances, and the same site with no drone near
    dr = {}; bk = {}
    for p in fl(q, "drone"): dr.setdefault(p.name.split("__")[1], []).append((score(load(p)), lines(load(p))))
    for p in fl(q, "background"): bk.setdefault(p.name.split("__")[1], []).append(score(load(p)))
    blk = lambda s, t: [s[i:i + 20].max() > t for i in range(0, len(s), 20)]
    aud = lambda l, n: np.pad(np.repeat(l > LT, 2), (0, max(0, n - 2 * len(l))))[:n]
    for n, t in LINES.items():
        print(f"   REAL {q} {n.split()[0]}:")
        for k, v in dr.items():
            S = np.concatenate([s for s, _ in v]); M = np.concatenate([aud(l, len(s)) for s, l in v])
            print(f"      drone  {k:18s} {len(S) / 120:5.1f} min: noticed in {np.mean(sum((blk(s, t) for s, _ in v), [])):.0%} of 10 s stretches; clearly audible {M.mean():.0%} of the time, and flagged {np.mean(S[M] > t) if M.any() else 0:.0%} of that")
        for k, v in bk.items(): print(f"      none   {k:18s} {sum(map(len, v)) / 120:5.1f} min: {sum(events(s, t) for s in v)} alarms, {np.mean(sum((blk(s, t) for s in v), [])):.0%} of 10 s stretches")
if "feb10" in HOLD:
    for n, t in LINES.items():
        for h in ("Freeflight30", "Freeflightlow"):
            v = [score(load(p)) for p in F3 if p.name.startswith("rawfeb10") and h in p.name]; print(f"   REAL 10-inch {h[10:]:3s} {n.split()[0]:6s} noticed in {sum(s.max() > t for s in v)}/{len(v)} recordings, {np.mean(np.concatenate(v) > t):.0%} of the time")
for p in sorted((T / "new/lund").glob("lund__*.npy")):
    gt = np.genfromtxt(T / "new/lund" / (p.stem[6:] + "__ground_truth.csv"), delimiter=",", skip_header=1, usecols=(1, 2, 3, 4)); s = score(load(p)); r = np.interp(np.arange(len(s)) * .5 + 2., gt[:, 0], np.linalg.norm(gt[:, 1:], axis=1) / .3048, left=np.nan, right=np.nan)
    print(f"   Lund {p.stem[6:]}: " + "  ".join(f"{a}-{b} ft " + "/".join(f"{np.mean(s[(r >= a) & (r < b)] > t):.0%}" for t in LINES.values()) for a, b in ((0, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 5000)) if ((r >= a) & (r < b)).any()))
M = []; print("   test hours: " + " ".join(f"{p.stem[-16:-8]}:{events(s, LINES[list(LINES)[0]])}" for p, s in zip(nyte, ste)))
if M:
    sm = [score(np.load(p)) for p in M]
    for n, t in LINES.items(): e = [events(s, t) for s in sm]; print(f"   EXTRA OUTDOOR HOURS {n.split()[0]}: {sum(e)} alarms in {sum(map(len, sm)) / 7200:.1f} h {e}")
    print("   which: " + " ".join(f"{p.stem[-20:-1]}:{s.max():.1f}" for p, s in zip(M, sm)) + "  lines " + " ".join(f"{t:.1f}" for t in LINES.values()))
mac = [0]; ram = [0]
def hook(m, i, o): mac[0] += o[0].numel() * m.kernel_size[0] * m.kernel_size[1] * m.in_channels // m.groups; ram[0] = max(ram[0], i[0][0].numel() + o[0].numel())
hs = [m.register_forward_hook(hook) for m in net.modules() if isinstance(m, nn.Conv2d)]; net(feat(torch.randn(1, W2, device=dev))); print(f"   SIZE: {par:,} weights, {mac[0] / 1e6:.2f} million multiplies per 2 s window, largest layer needs {ram[0] / 1024:.0f} KB at one byte each")
torch.save(net.state_dict(), T / "cache" / f"net_{WHO}_{SEED}_{WIDE}.pt")
