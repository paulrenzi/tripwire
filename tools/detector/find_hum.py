"""Find drone-like stretches in long recordings: trained net score plus hum strength.  find_hum.py net.pt a.wav b.wav ..."""
import sys, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from scipy.io import wavfile
torch.set_num_threads(4); FS = 16000; W2 = 2 * FS; win = torch.hann_window(1024)
def feat(x):
    S = torch.stft(x, 1024, 512, window=win, center=False, return_complex=True).abs().square()[:, 8:264]; L = 10 * torch.log10(S + 1e-10)
    m = F.avg_pool1d(F.pad(L.transpose(1, 2), (16, 16), mode="replicate"), 33, 1).transpose(1, 2); return ((L - m).clamp(-6, 15) / 5)[:, None]
class Net(nn.Module):
    def __init__(s, c=(16, 24, 32, 48, 64)):
        super().__init__(); L = [nn.Conv2d(1, c[0], (7, 3), (2, 2), (3, 1), bias=False), nn.BatchNorm2d(c[0]), nn.ReLU()]
        for a, b, st in zip(c[:-1], c[1:], ((2, 1), (2, 2), (2, 1), (2, 2))): L += [nn.Conv2d(a, a, (5, 3), st, (2, 1), groups=a, bias=False), nn.BatchNorm2d(a), nn.ReLU(), nn.Conv2d(a, b, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU()]
        s.f = nn.Sequential(*L); s.d = nn.Dropout(.2); s.o = nn.Linear(c[-1] * 2, 1)
    def forward(s, x): h = s.f(x); return s.o(s.d(torch.cat([h.mean((2, 3)), h.amax((2, 3))], 1)))[:, 0]
net = Net(); net.load_state_dict(torch.load(sys.argv[1], map_location="cpu")); net.eval(); C = np.arange(150, 650, 3.); f1 = FS / 1024
for p in sys.argv[2:]:
    fs, x = wavfile.read(p); y = torch.tensor(x.astype(np.float32) / 32768.).unfold(0, W2, FS); y = y / (y.std(1, keepdim=True) + 1e-6); y = y + 1e-4 * torch.randn_like(y); s, D = [], []
    with torch.no_grad():
        for i in range(0, len(y), 128): q = feat(y[i:i + 128]); s.append(net(q)); D.append(q.mean(3)[:, 0] * 5)
    s = torch.cat(s).numpy(); D = np.pad(torch.cat(D).numpy(), ((0, 0), (8, 0))); idx = np.array([[min(263, int(round(c * h / f1))) for h in range(1, 8)] for c in C]); comb = np.clip(D, 0, 12)[:, idx].mean(2); hum = C[comb.argmax(1)]; st = comb.max(1)
    sm = np.convolve(s, np.ones(3) / 3, "same"); on = sm > np.maximum(0., np.percentile(sm, 85)); print(f"== {p.split('/')[-1]} {len(x) / fs:.0f} s; net score 50/90/99%: {np.percentile(sm, 50):.1f} {np.percentile(sm, 90):.1f} {np.percentile(sm, 99):.1f}")
    i = 0; seg = []
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and (on[j + 1] or (j + 2 < len(on) and on[j + 2])): j += 1
            if j - i >= 2: seg.append((sm[i:j + 1].mean() * min(j - i + 1, 10), i, j + 1))
            i = j + 1
        else: i += 1
    for _, a, b in sorted(sorted(seg, reverse=True)[:22], key=lambda q: q[1]): print(f"  {a:5d}-{b:5d} s  net {sm[a:b].mean():5.1f}  hum {np.median(hum[a:b]):4.0f} Hz  strength {st[a:b].mean():4.1f}  {a // 60}:{a % 60:02d}")
