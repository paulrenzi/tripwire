"""What set the detector off last night?  Goes over a long recording from the board and lists every alarm, with a clip of each to listen to.
   python -I -B outdoor.py <recordings folder> [--place backyard] [--keep]
The folder is what tools/wifi_listener.py (tripwire-firmware) writes: one folder per connection, each with audio-*.wav and events.jsonl.
Scores the sound the way the board does: the same net, twice a second, averaged over five. Counts alarms at two lines:
  one post     the board's normal line
  two posts    the lower line for posts that must agree in twos (`line pair`); one post alone should cross it about 0.6 times an hour
Crossings less than a minute apart count once, as everywhere else in these tools. Clips go to <recordings folder>/alarms.
--keep saves the sound as <tw-audio>/npy7/ours_<place>__<date>.npy, 16 kHz int16, ready to train on. Only do that when no drone flew.
  Set TW_AUDIO to the tw-audio folder and TW_NET to the net's name if they aren't the defaults below."""
import json, os, sys, time, wave
from datetime import datetime
from pathlib import Path
import numpy as np, torch
sys.dont_write_bytecode = True
T = Path(os.environ.get("TW_AUDIO", "C:/Users/paulm/tw-audio")); NAME = os.environ.get("TW_NET", "wide_none_0"); FS, HOP, W, STEP = 16000, 512, 62 * 512, 16 * 512
LINES = {"one post": 3.45, "two posts": 1.95}; t0 = time.time()


def model():
    """The net from bench.py's own copy of it, so there is one description of what the board runs."""
    import torch.nn as nn

    class Net(nn.Module):
        def __init__(s, c=(16, 24, 32, 48, 64)):
            super().__init__(); L = [nn.Conv2d(1, c[0], (7, 3), (2, 2), (3, 1), bias=False), nn.BatchNorm2d(c[0]), nn.ReLU()]
            for a, b, st in zip(c[:-1], c[1:], ((2, 1), (2, 2), (2, 1), (2, 2))): L += [nn.Conv2d(a, a, (5, 3), st, (2, 1), groups=a, bias=False), nn.BatchNorm2d(a), nn.ReLU(), nn.Conv2d(a, b, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU()]
            s.f = nn.Sequential(*L); s.d = nn.Dropout(.2); s.o = nn.Linear(c[-1] * 2, 1)
        def forward(s, x): h = s.f(x); return s.o(s.d(torch.cat([h.mean((2, 3)), h.amax((2, 3))], 1)))[:, 0]
    n = Net(); n.load_state_dict(torch.load(T / "cache" / f"net41_{NAME}.pt", map_location="cpu", weights_only=True)); return n.eval()


@torch.no_grad()
def score(net, x):
    """One raw score per 0.512 s, then the average of the last five, as the board gives them."""
    import torch.nn.functional as F
    if len(x) < W: return np.zeros(0)
    y = torch.from_numpy(x).unfold(0, W, STEP); win = torch.hann_window(1024); o = []
    for j in range(0, len(y), 256):
        u = y[j:j + 256].float(); u = u - u.mean(1, keepdim=True); u = u / (u.std(1, keepdim=True) + 1e-6)
        S = torch.stft(u, 1024, HOP, window=win, center=False, return_complex=True).abs().square()[:, 8:264]; L = 10 * torch.log10(S + 3.84e-6); m = F.avg_pool1d(F.pad(L.transpose(1, 2), (16, 16), mode="replicate"), 33, 1).transpose(1, 2)
        o.append(net(((L - m).clamp(-6, 15) / 5)[:, None]))
    r = torch.cat(o).numpy(); return np.convolve(r, np.ones(5) / 5, "valid") if len(r) >= 5 else np.zeros(0)


def session(d):
    """One connection's sound as one array, and the clock time it began."""
    start = None
    for q in (d / "events.jsonl").read_text("utf-8").splitlines():
        try: e = json.loads(q)
        except ValueError: continue                                         # a line cut short when the power went
        if e.get("type") == "recording": start = datetime.fromisoformat(e["received_at"]).astimezone(); break
    parts = []
    for p in sorted(d.glob("audio-*.wav")):
        try:
            with wave.open(str(p)) as w: assert w.getparams()[:3] == (1, 2, FS), p; parts.append(np.frombuffer(w.readframes(w.getnframes()), "<i2"))
        except (EOFError, wave.Error): print(f"  skipped {p.name}: cut short")
    return (np.concatenate(parts) if parts else np.zeros(0, np.int16)), start


def runs(s, line):
    """Groups of crossings, a minute apart or more: (first, last, highest) as score numbers."""
    k = np.flatnonzero(s > line)
    if not len(k): return []
    return [(g[0], g[-1], g[np.argmax(s[g])]) for g in np.split(k, np.flatnonzero(np.diff(k) > 60 * FS / STEP) + 1)]


def main():
    a = sys.argv[1:]; keep = "--keep" in a; a = [q for q in a if q != "--keep"]; place = a.pop(a.index("--place") + 1) if "--place" in a else "outdoors"; a = [q for q in a if q != "--place"]
    if len(a) != 1: sys.exit(__doc__)
    root = Path(a[0]); net = model(); hours = 0.; total = dict.fromkeys(LINES, 0); clips = root / "alarms"; rows = []
    days = sorted(p.parent for p in root.glob("**/events.jsonl"))
    if not days: sys.exit(f"No recordings in {root}: it should hold the folders that wifi_listener.py makes.")
    for d in days:
        x, start = session(d)
        if len(x) < 5 * FS or start is None: continue
        s = score(net, x); hours += len(x) / FS / 3600; quiet = float(np.mean(np.abs(x[::97]) < 2)); print(f"{start:%b %d %I:%M%p}  {len(x) / FS / 60:.0f} min" + (f"  WARNING: silent {quiet:.0%} of the time. Check the microphone" if quiet > .5 else ""))
        for name, line in LINES.items(): total[name] += len(runs(s, line))
        for i, j, top in runs(s, LINES["two posts"]):
            at = lambda k: ((k + 4) * STEP + W) / FS                        # when the board would have said it
            when = datetime.fromtimestamp(start.timestamp() + at(i)); clips.mkdir(exist_ok=True); c = clips / f"{when:%Y%m%d-%H%M%S}_{s[top]:.1f}.wav"; mid = int(at(top) * FS)
            with wave.open(str(c), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes(x[max(0, mid - 10 * FS):mid + 4 * FS].tobytes())
            f = np.abs(np.fft.rfft(x[max(0, mid - 4 * FS):mid].astype(float) * np.hanning(min(mid, 4 * FS)))); hz = np.fft.rfftfreq(min(mid, 4 * FS), 1 / FS); ok = (hz > 100) & (hz < 4000)
            rows.append((s[top], f"  {when:%I:%M:%S%p}  score {s[top]:5.1f}  over the line {(j - i + 1) * STEP / FS:5.0f} s  loudest at {hz[ok][np.argmax(f[ok])]:4.0f} Hz  {'ALARM' if s[top] > LINES['one post'] else 'maybe'}  {c.name}"))
        if keep:
            o = T / "npy7"; o.mkdir(exist_ok=True); o = o / f"ours_{place}__{start:%Y%m%d_%H%M%S}.npy"; np.save(o, x); print(f"  kept {o.name}")
    print(f"\n{hours:.1f} hours with {NAME}")
    for name, line in LINES.items(): n = total[name]; print(f"  {name:9} (line {line:.2f}): {n} alarms" + (f", {n / hours:.2f} an hour" if hours >= 1 else ""))
    if rows: print("\nHighest first:"); [print(q) for _, q in sorted(rows, key=lambda r: -r[0])[:40]]; print(f"\nClips are in {clips}")
    if hours < 10: print("\nUnder 10 hours is too little to judge the rate by: a night or two is worth much more.")
    print(f"{time.time() - t0:.0f} s")


main()
