"""cnn41.py with echo: half of all sounds, drone or not, are blurred as rooms, walls and trees do it. Everything else is cnn41.py.
   Results go to runs41/echo_<set>_<seed>.json. The rest of this note is cnn41.py's.

cnn40.py's new recipe plus outdoor hours from many places (npy6), to cut false alarms.
   python -I -B cnn41.py <tw-audio> <held-out set> [steps] [seed 0-3] [wide]
Two whole places are held out in each run (by seed) and only used to count false alarms. In the other places three recordings in four are
trained on and the fourth helps to set the alarm line. Twice during training the net listens to all its training hours, and the stretches that
fool it most are then drawn more often. The fiber clips (npy4/fiber__*) are never trained on. Results go to runs41/wide_<set>_<seed>.json."""
import sys, json, time, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from pathlib import Path
T = Path(sys.argv[1]); WHO = sys.argv[2]; STEPS = int(sys.argv[3]) if len(sys.argv) > 3 else 1200; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 0; NEW = True
dev = "cuda"; FS = 16000; W2 = 2 * FS; torch.manual_seed(SEED); rng = np.random.default_rng(SEED); t00 = time.time()
ls = lambda d: sorted((T / d).glob("*.npy")); A = [p for p in ls("npy") + ls("npy2") if "zmore" not in p.name and not p.name.startswith("volanti__")]; has = lambda *k: [p for p in A if any(q in p.name for q in k)]
SRC = {"saar5": has("__fpv5"), "saar72": has("__fpv_72"), "saar73": has("__fpv_73"), "bat4": has("4inch"), "bat5": has("5inch"), "dji": has("djifpv"), "mavic": has("mavic-pro"), "mini4": has("mini-4-pro"), "mini3": has("mini3pro"), "m300": has("m300"), "typhoon": has("typhoon")}
F3 = ls("npy3"); fl = lambda s, k: [p for p in F3 if p.name.startswith(s + "__") and f"__{k}__" in p.name]; FIELD = ("feb10", "ariel", "may27"); N4 = [p for p in ls("npy4") if not p.name.endswith(".dist.npy")]; n4 = lambda *k: [p for p in N4 if all(q in p.name for q in k)]
for q in FIELD: SRC[q] = fl(q, "drone")
if NEW: SRC |= {"phantom4": n4("fraun__Phantom4"), "fmavic": n4("fraun__Mavic"), "align": n4("fraun__Align")}
FAR = FIELD + ("phantom4", "fmavic", "align")                             # drone at its real distance: train only on the seconds it can be made out
HOLD = {"feb10": ["feb10"], "ariel": ["ariel"], "may27": ["may27"], "all_saarmets": ["saar5", "saar72", "saar73"], "all_batear": ["bat4", "bat5", "mavic", "mini4"], "dji": ["dji"], "fraun": ["phantom4", "fmavic", "align"], "none": []}[WHO]
#        how often each FPV is drawn, and how far its pitch may be moved: small ones are slowed towards a 10-13 inch drone's hum (about 220-430 Hz)
WT = {"feb10": 3., "saar72": 2., "saar73": 2., "may27": 1.5, "ariel": 1.5, "dji": 1., "saar5": 1., "bat4": .7, "bat5": .7}; SLOW = {"saar5": (.45, 1.15), "bat4": (.45, 1.15), "bat5": (.45, 1.15), "saar72": (.55, 1.2), "saar73": (.55, 1.2), "dji": (.55, 1.2), "feb10": (.7, 1.3)}
fold = lambda p: int(p.name.split("__")[-1][0]); esc = [p for p in A if p.name.startswith("esc")]; mach = has("trimmer", "leafblower"); fw = has("fireworks"); bg = has("ambient__rural", "wind_1", "car_1", "Wind_recording")
NY = sorted((T / "npy2").glob("ny__*.npy"), key=lambda p: p.stem[-16:]); day = lambda p: p.stem[-16:-8]; DAYS = sorted({day(p) for p in NY}); DR = DAYS[SEED % 2::2]; rest = DAYS[1 - SEED % 2::2]; DC = rest[SEED // 2 % 2::2]
nytr = [p for p in NY if day(p) in DR]; nycal = [p for p in NY if day(p) in DC]; nyte = [p for p in NY if day(p) not in DR + DC]; assert len(NY) == 30 and not set(map(day, nytr)) & set(map(day, nycal + nyte))
ORDER = ["westcoast", "coffee", "newengland", "hawaii", "sierra", "kenya", "amazon", "newyorkcity", "adelaide"]; P6 = [p for p in ls("npy6") if ".tmp" not in p.name]; where = lambda p: p.name.split("__")[0]
TEP = [ORDER[SEED * 2 % 9], ORDER[(SEED * 2 + 1) % 9]]; TRP = [q for q in ORDER if q not in TEP]; inn = lambda q: [p for p in P6 if where(p) == q]
widetr = {q: [p for k, p in enumerate(inn(q)) if k % 4 != 3] for q in TRP}; widecal = [p for q in TRP for k, p in enumerate(inn(q)) if k % 4 == 3]; widete = {q: inn(q) for q in TEP}
D16 = [p for p in P6 if where(p) == "drone16"]; SRC["flip"] = [p for p in D16 if "background" not in p.name and "replayed" not in p.name]; FAR += ("flip",); bg16 = [p for p in D16 if p not in SRC["flip"]]
aero = [p for p in P6 if where(p) == "aero"]; aerotr = [p for p in aero if "__tr__" in p.name]; aerote = [p for p in aero if "__te__plane__" in p.name]
PTE = ("land1305", "seg-13", "DJI_06_20260514", "DJI_15_20260514"); dup = ("seg-departure905", "DJI_15_20260514_144955__background__11"); plane = [p for p in n4("telnof__") if not any(d in p.name for d in dup)]; planetr = [p for p in plane if not any(d in p.name for d in PTE)]; planete = [p for p in plane if p not in planetr]
road = n4("elec__", "background"); STE = ("896a", "164", "782", "880"); roadte = [p for p in road if "-ch1" in p.name and any(s in p.name for s in STE)]; roadtr = [p for p in road if not any(s in p.name for s in STE)]
fsd = ls("npy5"); fsdtr = [p for p in fsd if "__tr__" in p.name]; fsdte = [p for p in fsd if "__te__" in p.name]; cls = lambda p: p.name.split("__")[2]
load = lambda p: np.load(p).astype(np.float32) / 32768.; Q = 2048.          # banks are kept as int16 (16 standard deviations of headroom) so two runs fit on the card


def bank(files, get=load, least=W2 * 2):
    xs = [];
    for p in files:
        x = get(p)
        if len(x): x = np.resize(x, max(len(x), least)); xs.append(np.clip(x / (x.std() + 1e-6) * Q, -32767, 32767).astype(np.int16))
    return torch.tensor(np.concatenate(xs)).to(dev)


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


def cut(b, n, lo=1., hi=1.):
    """n random 2 s pieces, each played at a random speed between lo and hi."""
    i = torch.randint(0, len(b) - 2 * W2, (n,), device=dev); r = torch.exp(torch.rand(n, device=dev) * np.log(hi / lo) + np.log(lo)); t = torch.arange(W2, device=dev)[None] * r[:, None]; k = t.long(); f = t - k; k = k + i[:, None]; return (b[k].float() * (1 - f) + b[k + 1].float() * f) / Q


def colour(x):
    """Random tone colour: another mic, another distance, another phone."""
    X = torch.fft.rfft(x); n = X.shape[1]; g = torch.randn(len(x), 1, 9, device=dev) * 5; g = F.interpolate(g, n, mode="linear", align_corners=True)[:, 0]; g = g - torch.rand(len(x), 1, device=dev) * 18 * torch.linspace(0, 1, n, device=dev)[None]
    return torch.fft.irfft(X * 10 ** (g / 20), W2)


def echo(x):
    """Half of the pieces get a random echo tail, 20-150 ms long, from 15 dB below the direct sound to 6 dB above it."""
    n = len(x); L = 8000; t = torch.arange(L, device=dev)[None] / FS; tau = torch.exp(torch.rand(n, 1, device=dev) * np.log(.15 / .02) + np.log(.02)); h = torch.randn(n, L, device=dev) * torch.exp(-t / tau)
    h = h / h.square().sum(1, keepdim=True).sqrt() * 10 ** (-(torch.rand(n, 1, device=dev) * 21 - 6) / 20) * (torch.rand(n, 1, device=dev) < .5); N = 40960; return x + torch.fft.irfft(torch.fft.rfft(x, N) * torch.fft.rfft(h, N), N)[:, :W2]


rms = lambda x: x.std(1, keepdim=True) + 1e-6


@torch.no_grad()
def lines(x):
    """How line-like each 2 s window is (one per second): the 8 strongest steady lines above the local average."""
    x = torch.as_tensor(np.asarray(x), device=dev).float()
    if len(x) < W2: return np.zeros(1)
    y = x.unfold(0, W2, FS); y = y / (y.std(1, keepdim=True) + 1e-6); return torch.cat([feat(y[j:j + 256]).mean(3)[:, 0].topk(8, 1)[0].mean(1) for j in range(0, len(y), 256)]).cpu().numpy()


LT = np.percentile(np.concatenate([lines(load(p)) for q in FIELD for p in fl(q, "background")]), 90)
def heard(p): x = load(p); k = np.flatnonzero(lines(x) > LT); return np.concatenate([x[i * FS:i * FS + W2] for i in k]) if len(k) else x[:0]


tr = {k: bank(v, heard, 1) if k in FAR else bank(v) for k, v in SRC.items() if k not in HOLD}; tr = {k: v.repeat(-(-3 * W2 // len(v))) if len(v) < 3 * W2 else v for k, v in tr.items()}; fpv = [k for k in tr if k in WT]; oth = [k for k in tr if k not in WT]
FBG = [p for q in FIELD if q not in HOLD for p in fl(q, "background")]; NYT = torch.tensor(np.concatenate([np.load(p) for p in nytr])).to(dev); BGT = bank(bg[::2] + FBG + bg16 + [p for p in aerotr if "__none__" in p.name] + (roadtr + [p for p in planetr if "background" in p.name] if NEW else []))
OT = bank((fsdtr if NEW else [p for p in esc if fold(p) <= 3]) + mach[::2] * 4 + fw[::2] * 2); PL = bank([p for p in planetr if "__drone__" in p.name] + [p for p in fsdtr if cls(p) == "Aircraft"] * 6 + [p for p in aerotr if "__plane__" in p.name]) if NEW else OT
def minutes(files, hours):
    o = []; per = max(1, int(np.ceil(hours * 60 / max(1, len(files)))))
    for p in files:
        x = np.load(p, mmap_mode="r"); m = len(x) // (FS * 60)
        if m < 1: o.append(np.asarray(x)); continue
        o += [np.asarray(x[k * FS * 60:(k + 1) * FS * 60]) for k in rng.permutation(m)[:per]]
    return np.concatenate(o)[:int(hours * 3600 * FS)]
ROAD = bank(roadtr)                                                        # roadside hours with air-raid sirens: a fixed share, or the other places drown them out
WIDE = torch.tensor(np.concatenate([minutes(f, 3.) for f in widetr.values() if f])).to(dev); HARD = None
def grab(b, n): i = torch.randint(0, len(b) - W2, (n,), device=dev); a = b[i[:, None] + torch.arange(W2, device=dev)[None]].float() / 32768.; return a / rms(a)
@torch.no_grad()
def mine(keep=6000):
    """The 2 s windows of the training hours that look most like a drone to the net as it stands, no more than 12 from one recording."""
    net.eval(); got = []
    for p in nytr + [p for f in widetr.values() for p in f] + roadtr:
        x = torch.as_tensor(np.load(p), device=dev)
        if len(x) < W2 * 2: continue
        y = x.unfold(0, W2, FS); z = []
        for j in range(0, len(y), 1024): u = y[j:j + 1024].float(); u = u / (u.std(1, keepdim=True) + 1e-6); z.append(net(feat(u + 1e-4 * torch.randn_like(u))))
        z = torch.cat(z); v, k = z.topk(min(12, len(z))); got += [(float(a), y[int(c)].cpu()) for a, c in zip(v, k)]
    net.train(); got.sort(key=lambda q: -q[0]); got = got[:keep]; print(f"   practice: {len(got)} stretches, scores {got[0][0]:.1f} to {got[-1][0]:.1f}", flush=True); return torch.stack([q[1] for q in got]).to(dev)
def back(n):
    i = torch.randint(0, len(NYT) - W2, (n,), device=dev); a = NYT[i[:, None] + torch.arange(W2, device=dev)[None]].float() / 32768.; b = cut(BGT, n); r = torch.rand(n, 1, device=dev); c = cut(ROAD, n); return torch.where(r < .3, a / rms(a), torch.where(r < .65, grab(WIDE, n), torch.where(r < .72, c / rms(c), b / rms(b))))


net = Net().to(dev); opt = torch.optim.AdamW(net.parameters(), 3e-3, weight_decay=1e-3); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 6e-3, STEPS); B = 384; H = B // 2; pw = np.array([WT[k] if NEW else 1. for k in fpv]); pw /= pw.sum(); PF = .8 if NEW else .7; t0 = time.time()
for step in range(STEPS):
    if step in (int(STEPS * .4), int(STEPS * .7)): HARD = mine()
    ks = [fpv[i] if u < PF or not oth else oth[j] for u, i, j in zip(rng.random(12), rng.choice(len(fpv), 12, p=pw), rng.integers(max(len(oth), 1), size=12))]; d = torch.cat([cut(tr[k], H // 12, *(SLOW.get(k, (.67, 1.5)) if NEW else (.67, 1.5))) for k in ks]); nn_ = B - len(d)
    m = int(nn_ * .8); o = torch.cat([cut(OT, m, .67, 1.5), cut(PL, nn_ - m, .67, 1.5)]); o = torch.where(torch.rand(nn_, 1, device=dev) < .55, o, torch.zeros_like(o)); s = echo(colour(torch.cat([d, o]))); b = back(B); b = torch.where(torch.rand(B, 1, device=dev) < .5, b, colour(b)); b = b / rms(b)
    if HARD is not None:
        q = torch.arange(len(d), len(d) + nn_ // 3, device=dev); h = HARD[torch.randint(0, len(HARD), (len(q),), device=dev)].float() / 32768.; b[q] = h / rms(h); s = s.clone(); s[q] = 0.
    snr = torch.rand(B, 1, device=dev) * 33 - 13; x = b + s / rms(s) * 10 ** (snr / 20) * (s.abs().amax(1, keepdim=True) > 0); y = torch.cat([torch.ones(len(d), device=dev), torch.zeros(nn_, device=dev)])
    with torch.autocast("cuda", torch.float16): z = net(feat(x))
    loss = F.binary_cross_entropy_with_logits(z.float(), y); opt.zero_grad(); loss.backward(); opt.step(); sch.step()
net.eval(); par = sum(p.numel() for p in net.parameters()); t1 = time.time(); del tr, OT, PL, BGT, NYT, WIDE, ROAD, HARD


@torch.no_grad()
def score(x):
    """Long sound -> one score each half second, averaged over 3 s."""
    x = np.asarray(x); x = np.resize(x, W2) if len(x) < W2 else x; x = torch.as_tensor(x, device=dev).float(); s = []
    for i in range(0, max(1, len(x) - W2 + 1), 3000 * 8000):
        y = x[i:i + 3000 * 8000 + W2 - 8000]
        if len(y) >= W2: y = y.unfold(0, W2, 8000); y = y / (y.std(1, keepdim=True) + 1e-6); y = y + 1e-4 * torch.randn_like(y); s += [net(feat(y[j:j + 256])) for j in range(0, len(y), 256)]
    s = torch.cat(s); return F.avg_pool1d(s[None, None], min(5, len(s)), 1)[0, 0].cpu().numpy()


def dba_t(x):
    f = torch.fft.rfftfreq(x.shape[-1], 1 / FS).to(dev); f2 = f.clamp(min=1) ** 2; g = 12194**2 * f2**2 / ((f2 + 20.6**2) * torch.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2)) * 1.2589; return torch.fft.irfft(torch.fft.rfft(x) * g, x.shape[-1]).std(-1, keepdim=True)
events = lambda s, t: int(((s > t) & ~np.r_[False, s[:-1] > t]).sum()); blk = lambda s, t: [s[i:i + 20].max() > t for i in range(0, len(s), 20)]
cal = [score(np.load(p)) for p in nycal + widecal]; far = {q: [score(np.load(p)) for p in f] for q, f in widete.items()}; fhrs = {q: sum(map(len, v)) / 7200 for q, v in far.items()}; ste = [score(np.load(p)) for p in nyte]; hrs = sum(map(len, ste)) / 7200
def pick(goal):                                                            # lowest line that gives at most `goal` alarms an hour on hours the net never trained on
    c = np.sort(np.concatenate(cal))[::-1]; h = sum(map(len, cal)) / 7200; best = c[0]
    for t in c[:: max(1, len(c) // 4000)][:1500]:
        if sum(events(s, t) for s in cal) / h > goal: break
        best = t
    return best
LINES = {"strict": max(s.max() for s in cal) + .1, "loose": pick(2.)}; name = f"echo_{WHO}_{SEED}"; R = {"name": name, "steps": STEPS, "weights": par, "hours": hrs, "lines": {k: float(v) for k, v in LINES.items()}}
S = {"old other sounds": [(p.name, score(load(p))) for p in [p for p in esc if fold(p) > 3] + mach[1::2] + fw[1::2]], "open other sounds": [(cls(p), score(load(p))) for p in fsdte], "plane": [(p.stem, score(load(p))) for p in planete if "__drone__" in p.name], "air base, no plane": [(p.stem, score(load(p))) for p in planete if "background" in p.name], "road": [(p.stem, score(load(p))) for p in roadte], "aero": [(p.stem, score(load(p))) for p in aerote],
     "fiber": [(p.stem[7:], score(load(p))) for p in n4("fiber__")], "electric": [(p.stem[6:], score(load(p))) for p in n4("elec__", "-ch1", "drone")], "itu": [(p.stem, score(load(p))) for p in has("itu__drone")]}
BG = [torch.tensor(load(p)).to(dev) for p in bg[1::2]] + [torch.tensor(np.load(p, mmap_mode="r")[m * FS * 60:(m + 1) * FS * 60].astype(np.float32) / 32768.).to(dev) for p in nyte for m in (5, 25, 45)]; DIST = (0, 150, 300, 500, 800); LEAD = (30, 40, 50); G = {}
builds = {"fiber": 14, "fiber2": 14} | ({"ten": 2} if WHO == "feb10" else {}) | ({"big72": 3, "big73": 3} if WHO == "all_saarmets" else {})
for k, reps in builds.items():
    for sp in ("37", "60"):
        P = np.load(T / "cache" / f"fly{sp}_{k}.npy", mmap_mode="r"); g = G[f"{k} at {sp} mph"] = {}
        for j, d in enumerate(DIST):
            q = torch.tensor(np.asarray(P[:, j])).to(dev)
            for L in LEAD:
                o = []
                for r in range(reps):
                    for u in q: b = BG[rng.integers(len(BG))]; b = b.repeat(-(-(len(u) + 1) // len(b)) + 1); i = rng.integers(0, len(b) - len(u)); b = b[i:i + len(u)]; o.append(score((b / dba_t(b) + u * 10 ** (L / 20)).cpu().numpy()).max())
                g[d, L] = np.array(o)
print(f"##### {name}: held out {WHO}, wide recipe, places held out {' and '.join(TEP)} ({par:,} weights, {t1 - t0:.0f} s training, {time.time() - t00:.0f} s in all, outdoor hours {len(nytr)} train / {len(nycal)} to set the line / {len(nyte)} test)")
for n, t in LINES.items():
    r = R[n] = {}; r["false alarms"] = [events(s, t) for s in ste]; r["days"] = [day(p) for p in nyte]; share = lambda k: float(np.mean([s.max() > t for _, s in S[k]])); r["other old"], r["other open"], r["itu"] = share("old other sounds"), share("open other sounds"), share("itu"); bad = {}
    for c, s in S["open other sounds"]: bad.setdefault(c, []).append(s.max() > t)
    r["fools"] = {c: [int(sum(v)), len(v)] for c, v in sorted(bad.items(), key=lambda q: -np.mean(q[1])) if sum(v)}; r["plane"] = float(np.mean(sum((blk(s, t) for _, s in S["plane"]), []))); r["air base alarms"] = {k: events(s, t) for k, s in S["air base, no plane"]}; r["road alarms"] = {k[6:]: events(s, t) for k, s in S["road"]}; r["road minutes"] = sum(len(s) for _, s in S["road"]) / 120
    r["fiber"] = {k: [bool(s.max() > t), float(np.mean(s > t))] for k, s in S["fiber"]}; r["electric"] = {k: [bool(s.max() > t), float(np.mean(s > t))] for k, s in S["electric"]}; r["pass"] = {k: {f"{d}/{L}": float(np.mean(g[d, L] > t)) for d in DIST for L in LEAD} for k, g in G.items()}
    print(f" {n}: false alarms {sum(r['false alarms'])} in {hrs:.1f} h | sounds that set it off: old set {r['other old']:.1%}, open set {r['other open']:.1%} | big propeller planes {r['plane']:.0%} of 10 s stretches | roadside with sirens {sum(r['road alarms'].values())} alarms in {r['road minutes']:.0f} min | ITU flights {r['itu']:.0%}")
    r["aero"] = float(np.mean([s.max() > t for _, s in S["aero"]])) if S["aero"] else None; print(f"   low-flying aircraft that set it off: {r['aero']} of {len(S['aero'])}")
    r["places"] = {q: [sum(events(s, t) for s in v), fhrs[q]] for q, v in far.items()}; print("   PLACES never heard: " + ", ".join(f"{q} {a} alarms in {h:.1f} h" for q, (a, h) in r["places"].items()))
    print("   FIBER   " + "   ".join(f"{k.replace('__drone__', ' ')} {'YES' if v[0] else 'no'} {v[1]:.0%}" for k, v in r["fiber"].items())); print("   electric " + "   ".join(f"{k.replace('__drone__', ' ')} {'YES' if v[0] else 'no'} {v[1]:.0%}" for k, v in r["electric"].items()))
    for k in G: print(f"   {k:16s} lead 30/40/50 at " + "   ".join(f"{d} ft " + "/".join(f"{r['pass'][k][f'{d}/{L}']:.0%}" for L in LEAD) for d in DIST))
    print("   what fools it: " + ", ".join(f"{c} {a}/{b}" for c, (a, b) in list(r["fools"].items())[:12]))
for q in [q for q in HOLD if q in FIELD]:
    dr = {}; bk = {}
    for p in fl(q, "drone"): dr.setdefault(p.name.split("__")[1], []).append((score(load(p)), lines(load(p))))
    for p in fl(q, "background"): bk.setdefault(p.name.split("__")[1], []).append(score(load(p)))
    aud = lambda l, n: np.pad(np.repeat(l > LT, 2), (0, max(0, n - 2 * len(l))))[:n]
    for n, t in LINES.items():
        for k, v in dr.items(): s = np.concatenate([a for a, _ in v]); M = np.concatenate([aud(l, len(a)) for a, l in v]); w = float(np.mean(sum((blk(a, t) for a, _ in v), []))); c = float(np.mean(s[M] > t)) if M.any() else 0.; R[n].setdefault("real", {})[f"{q} {k}"] = [w, c]; print(f"   REAL {q} {n:6s} drone {k:18s} {len(s) / 120:5.1f} min: noticed in {w:.0%} of 10 s stretches, flagged {c:.0%} of the clearly audible time")
        e = sum(events(s, t) for v in bk.values() for s in v); m = sum(len(s) for v in bk.values() for s in v) / 120; R[n].setdefault("real none", {})[q] = [e, m]; print(f"   REAL {q} {n:6s} no drone: {e} alarms in {m:.0f} min")
if "feb10" in HOLD:
    for n, t in LINES.items():
        for h in ("Freeflight30", "Freeflightlow"): v = [score(load(p)) for p in F3 if p.name.startswith("rawfeb10") and h in p.name]; a = [sum(s.max() > t for s in v), len(v), float(np.mean(np.concatenate(v) > t))]; R[n].setdefault("ten inch", {})[h[10:]] = [int(a[0]), a[1], a[2]]; print(f"   REAL 10-inch {h[10:]:3s} {n:6s} noticed in {a[0]}/{a[1]} recordings, {a[2]:.0%} of the time")
BINS = ((0, 100), (100, 200), (200, 300), (300, 500), (500, 800))
for k in [k for k in HOLD if k in ("phantom4", "fmavic", "align")]:         # real flights with measured distance
    s, r = [], []
    for p in SRC[k]: a = score(load(p)); d = np.load(p.with_name(p.stem + ".dist.npy")); s.append(a); r.append(np.interp(np.arange(len(a)) * .5 + 2., np.arange(len(d)) * .5, d))
    s, r = map(np.concatenate, (s, r))
    for n, t in LINES.items(): o = {f"{a}-{b}": [float(np.mean(s[m] > t)), int(m.sum() // 2)] for a, b in BINS if (m := (r >= a) & (r < b)).sum() > 20}; R[n].setdefault("distance", {})[k] = o; print(f"   DISTANCE {k:9s} {n:6s} " + "   ".join(f"{b} ft {v[0]:.0%} of {v[1]} s" for b, v in o.items()))
for p in sorted((T / "new/lund").glob("lund__*.npy")):
    gt = np.genfromtxt(T / "new/lund" / (p.stem[6:] + "__ground_truth.csv"), delimiter=",", skip_header=1, usecols=(1, 2, 3, 4)); s = score(load(p)); r = np.interp(np.arange(len(s)) * .5 + 2., gt[:, 0], np.linalg.norm(gt[:, 1:], axis=1) / .3048, left=np.nan, right=np.nan); o = {f"{a}-{b}": [float(np.mean(s[m] > t)) for t in LINES.values()] for a, b in ((0, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 5000)) if (m := (r >= a) & (r < b)).any()}
    R.setdefault("lund", {})[p.stem[6:]] = o; print(f"   Lund {p.stem[6:]}: " + "  ".join(f"{k} ft " + "/".join(f"{v:.0%}" for v in w) for k, w in o.items()))
print("   test hours: " + " ".join(f"{day(p)}:{events(s, LINES['strict'])}" for p, s in zip(nyte, ste)) + f"   ({time.time() - t00:.0f} s, {torch.cuda.max_memory_allocated() / 1e9:.1f} GB)")
(T / "runs41").mkdir(exist_ok=True); json.dump(R, open(T / "runs41" / f"{name}.json", "w"), indent=1); torch.save(net.state_dict(), T / "cache" / f"net41_{name}.pt")
