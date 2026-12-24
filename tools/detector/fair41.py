"""Scores saved nets on outdoor places and on the fiber and ten-inch recordings, and compares them at the SAME false-alarm rate.

  python fair41.py preview            the finished cnn40 nets on every new place (none of them ever heard one)
  python fair41.py pairs              each cnn41 net against the cnn40 nets of the same run, on the two places that cnn41 net never heard
"""
import json, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from pathlib import Path

T = Path("C:/Users/paulm/tw-audio"); FS = 16000; W2 = 2 * FS; dev = "cuda"; win = torch.hann_window(1024, device=dev); t0 = time.time()
ORDER = ["westcoast", "coffee", "newengland", "hawaii", "sierra", "kenya", "amazon", "newyorkcity", "adelaide"]
MODE = sys.argv[1]; HOURS = float(sys.argv[2]) if len(sys.argv) > 2 else 2.; ONLY = sys.argv[3] if len(sys.argv) > 3 else ""


def feat(x):
    S = torch.stft(x, 1024, 512, window=win, center=False, return_complex=True).abs().square()[:, 8:264]; L = 10 * torch.log10(S + 1e-10)
    m = F.avg_pool1d(F.pad(L.transpose(1, 2), (16, 16), mode="replicate"), 33, 1).transpose(1, 2); return ((L - m).clamp(-6, 15) / 5)[:, None]


class Net(nn.Module):
    def __init__(s, c=(16, 24, 32, 48, 64)):
        super().__init__(); L = [nn.Conv2d(1, c[0], (7, 3), (2, 2), (3, 1), bias=False), nn.BatchNorm2d(c[0]), nn.ReLU()]
        for a, b, st in zip(c[:-1], c[1:], ((2, 1), (2, 2), (2, 1), (2, 2))): L += [nn.Conv2d(a, a, (5, 3), st, (2, 1), groups=a, bias=False), nn.BatchNorm2d(a), nn.ReLU(), nn.Conv2d(a, b, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU()]
        s.f = nn.Sequential(*L); s.d = nn.Dropout(.2); s.o = nn.Linear(c[-1] * 2, 1)
    def forward(s, x): h = s.f(x); return s.o(s.d(torch.cat([h.mean((2, 3)), h.amax((2, 3))], 1)))[:, 0]


@torch.no_grad()
def scores(nets, x):
    """Every net on one recording: the spectrogram is made once.  Returns [nets, half seconds], averaged over 3 s as in the detector."""
    x = np.asarray(x); x = np.resize(x, W2) if len(x) < W2 else x; x = torch.as_tensor(x, device=dev).float(); out = [[] for _ in nets]
    y = x.unfold(0, W2, 8000)
    for j in range(0, len(y), 1024):
        u = y[j:j + 1024]; u = u / (u.std(1, keepdim=True) + 1e-6); q = feat(u + 1e-4 * torch.randn_like(u))
        for k, n in enumerate(nets): out[k].append(n(q))
    s = torch.stack([torch.cat(o) for o in out]); return F.avg_pool1d(s[:, None], min(5, s.shape[1]), 1)[:, 0].cpu().numpy()


def load(name, folder):
    n = Net().to(dev); n.load_state_dict(torch.load(T / "cache" / f"{dict(runs41='net41', runs41_first='net41first').get(folder, 'net40')}_{name}.pt", map_location=dev)); n.eval()
    j = json.load(open(T / folder / f"{name}.json")); j["name"] = j["name"].replace("wide", "first") if folder.endswith("41_first") else j["name"]; return n, j


events = lambda s, t: int(((s > t) & ~np.r_[False, s[:-1] > t]).sum())


def calls(s, t):
    """Alarms a person would count: crossings less than a minute after the last loud moment belong to the same alarm."""
    k = np.flatnonzero(s > t); return 0 if not len(k) else 1 + int((np.diff(k) > 120).sum())


P6 = sorted(p for p in (T / "npy6").glob("*.npy") if ".tmp" not in p.name); where = lambda p: p.name.split("__")[0]


def take(place, hours):
    """An even spread of recordings from one place, at most 10 minutes from each."""
    f = [p for p in P6 if where(p) == place]; need = int(np.ceil(hours * 6)); f = f if len(f) <= need else [f[int((k + .5) * len(f) / need)] for k in range(need)]
    per = max(600, int(hours * 3600 / max(1, len(f)))); o = []
    for p in f: x = np.load(p, mmap_mode="r"); m = min(len(x), per * FS); a = max(0, (len(x) - m) // 2); o.append(np.asarray(x[a:a + m]))
    return o


fib = sorted((T / "npy4").glob("fiber__*.npy")) + sorted((T / "npy4").glob("field__*.npy")); ten = sorted((T / "npy3").glob("rawfeb10*.npy")); STE = ("896a", "164", "782", "880"); road = [p for p in sorted((T / "npy4").glob("elec__*-ch1*.npy")) if "background" in p.name and any(s in p.name for s in STE)]; aero = sorted((T / "npy6").glob("aero__te__plane__*.npy"))
NY = sorted((T / "npy2").glob("ny__*.npy"), key=lambda p: p.stem[-16:]); day = lambda p: p.stem[-16:-8]; DAYS = sorted({day(p) for p in NY})


def nytest(seed): DR = DAYS[seed % 2::2]; rest = DAYS[1 - seed % 2::2]; DC = rest[seed // 2 % 2::2]; return [p for p in NY if day(p) not in DR + DC]


def line_for(S, per_hour, count=events):
    """Lowest alarm line that gives at most per_hour false alarms an hour over these recordings."""
    h = sum(map(len, S)) / 7200; c = np.sort(np.concatenate(S))[::-1]; best = c[0] + 1e-3
    for t in c[::max(1, len(c) // 6000)]:
        if sum(count(s, t) for s in S) / h > per_hour: break
        best = t
    return best


def show(tag, nets, js, amb, use_ten):
    """amb: {place: list of recordings}"""
    A = {q: [scores(nets, x) for x in v] for q, v in amb.items()}; Fb = {p.stem[7:]: scores(nets, np.load(p)) for p in fib}; Tn = [scores(nets, np.load(p)) for p in ten]; Rd = [scores(nets, np.load(p)) for p in road]; Ae = [scores(nets, np.load(p)) for p in aero]; out = []
    for k, r in enumerate(js):
        o = {"name": r["name"]}; hrs = {q: sum(s.shape[1] for s in v) / 7200 for q, v in A.items()}; L = r["lines"]["strict"]
        o["own line"] = {q: round(sum(events(s[k], L) for s in v) / hrs[q], 2) for q, v in A.items()}
        o["own calls"] = {q: round(sum(calls(s[k], L) for s in v) / hrs[q], 2) for q, v in A.items()}; o["own road"] = sum(calls(s[k], L) for s in Rd)
        allS = [s[k] for v in A.values() for s in v]
        for rate, cnt, key in ((1., events, 1.), (.2, events, .2), (1., calls, "1 merged"), (.2, calls, "0.2 merged")):
            t = line_for(allS, rate, cnt); sh = lambda w: float(np.mean([np.mean(v[k] > t) for n, v in Fb.items() if w(n)]))
            o[key] = {"line": float(t), "sure close": sh(lambda n: n.startswith("sure") and "far" not in n and "distant" not in n), "sure distant": sh(lambda n: "distant" in n), "far": sh(lambda n: "faraway" in n), "likely": sh(lambda n: n.startswith("likely")), "racers": sh(lambda n: n.startswith("race")), "mavic": sh(lambda n: n.startswith("mavic"))}
            o[key]["road alarms"] = sum(calls(s[k], t) for s in Rd); o[key]["aircraft"] = float(np.mean([s[k].max() > t for s in Ae]))
            if use_ten(r["name"]): o[key]["ten inch"] = float(np.mean(np.concatenate([s[k] for s in Tn]) > t))
        out.append(o)
    print(f"== {tag}: " + ", ".join(f"{q} {h:.1f} h" for q, h in hrs.items())); return out


if MODE == "preview":
    names = sorted(p.stem for p in (T / "runs40").glob("*.json")); nets, js = zip(*[load(n, "runs40") for n in names]); amb = {q: take(q, HOURS) for q in ORDER}; amb = {q: v for q, v in amb.items() if v}
    R = show("finished nets on new places, false alarms an hour at each net's own strict line", nets, js, amb, lambda n: "feb10" in n)
    for o in R: print(f"  {o['name']:20s} " + "  ".join(f"{q} {v:5.1f}" for q, v in o["own line"].items()))
    for a in ("new", "old"): S = [o for o in R if o["name"].startswith(a)]; print(f"  AVERAGE {a}  " + "  ".join(f"{q} {np.mean([o['own line'][q] for o in S]):5.1f}" for q in amb))
    for rate in (1., .2):
        print(f"  with the line moved so there are {rate:g} false alarms an hour over all these places:")
        for a in ("new", "old"): S = [o[rate] for o in R if o["name"].startswith(a)]; print(f"    {a}: " + ", ".join(f"{k} {np.mean([s[k] for s in S if k in s]):.0%}" for k in ("sure close", "sure distant", "far", "likely", "racers", "mavic", "ten inch")))
else:
    G = {"wide": [], "first": [], "new": [], "old": []}
    for p in sorted((T / "runs41").glob(f"wide_{ONLY}*.json")):
        who, seed = p.stem[5:].rsplit("_", 1); seed = int(seed); N = [load(p.stem, "runs41")] + ([load(p.stem, "runs41_first")] if (T / "runs41_first" / f"{p.stem}.json").exists() else []) + [load(f"{a}_{who}_{seed}", "runs40") for a in ("new", "old") if (T / "runs40" / f"{a}_{who}_{seed}.json").exists()]
        nets, js = zip(*N); amb = {"new york": [np.load(q) for q in nytest(seed)]} | {q: take(q, HOURS) for q in (ORDER[seed * 2 % 9], ORDER[(seed * 2 + 1) % 9])}
        for o in show(p.stem[5:], nets, js, amb, lambda n: "feb10" in n):
            G[o["name"].split("_")[0]].append(o); print(f"  {o['name']:20s} own line: " + "  ".join(f"{q} {v:5.2f}/h" for q, v in o["own line"].items()) + "   at 0.2/h: " + ", ".join(f"{k} {v:.0%}" for k, v in o[.2].items() if k != "line"))
    for a, S in G.items():
        if S:
            print(f"AVERAGE {a:5s} of {len(S)}: own line, new places {np.mean([v for o in S for q, v in o['own line'].items() if q != 'new york']):.2f}/h, new york {np.mean([o['own line']['new york'] for o in S]):.2f}/h")
            for rate in (1., .2): print(f"      at {rate:g} false alarms/h: " + ", ".join(f"{k} {np.mean([o[rate][k] for o in S if k in o[rate]]):.0%}" for k in ("sure close", "sure distant", "far", "likely", "racers", "mavic", "ten inch") if any(k in o[rate] for o in S)))
    json.dump(G, open(T / "runs41" / f"pairs{ONLY}.txt.json", "w"), indent=1)
print(f"({time.time() - t0:.0f} s)")
