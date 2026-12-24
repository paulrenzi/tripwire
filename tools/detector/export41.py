"""Turns a trained net (cnn41.py) into C for the board, plus test sound with the scores PyTorch gives it.
   python -I -B export41.py <tw-audio> <net name, e.g. wide_none_0> <tripwire-firmware> <alarm line>/<line for pairs> <clip.npy> [clip.npy ...]
Writes components/tw_net/tw_net_weights.h and components/tw_net/test/net_vectors.bin. Batch norm is folded into the weights.
The line for pairs comes from pairs41.py: it's for posts where two must agree. wide_none_0 has 3.45/1.95.
The clips end up in a public repo: use only sound whose licence allows it, never the fiber test clips."""
import sys, struct, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from pathlib import Path
T, NAME, FW, (LINE, PAIR), CLIPS = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), map(float, sys.argv[4].split("/")), sys.argv[5:]
assert CLIPS and not any("fiber" in c for c in CLIPS); W2, HOP, FFT = 32000, 512, 1024


class Net(nn.Module):                                                       # the same layers as cnn41.py
    def __init__(s, c=(16, 24, 32, 48, 64)):
        super().__init__(); L = [nn.Conv2d(1, c[0], (7, 3), (2, 2), (3, 1), bias=False), nn.BatchNorm2d(c[0]), nn.ReLU()]
        for a, b, st in zip(c[:-1], c[1:], ((2, 1), (2, 2), (2, 1), (2, 2))): L += [nn.Conv2d(a, a, (5, 3), st, (2, 1), groups=a, bias=False), nn.BatchNorm2d(a), nn.ReLU(), nn.Conv2d(a, b, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU()]
        s.f = nn.Sequential(*L); s.d = nn.Dropout(.2); s.o = nn.Linear(c[-1] * 2, 1)
    def forward(s, x): h = s.f(x); return s.o(s.d(torch.cat([h.mean((2, 3)), h.amax((2, 3))], 1)))[:, 0]


def feat(x):
    S = torch.stft(x, FFT, HOP, window=torch.hann_window(FFT), center=False, return_complex=True).abs().square()[:, 8:264]; L = 10 * torch.log10(S + 1e-10); m = F.avg_pool1d(F.pad(L.transpose(1, 2), (16, 16), mode="replicate"), 33, 1).transpose(1, 2)
    return ((L - m).clamp(-6, 15) / 5)[:, None]


net = Net(); net.load_state_dict(torch.load(T / "cache" / f"net41_{NAME}.pt", map_location="cpu", weights_only=True)); net.eval(); f = net.f; out = []


def fold(conv, bn):
    s = bn.weight / torch.sqrt(bn.running_var + bn.eps); return (conv.weight * s[:, None, None, None]).detach().numpy(), (bn.bias - bn.running_mean * s).detach().numpy()


def arr(name, a):
    a = np.asarray(a, np.float32).ravel(); rows = [", ".join(f"{v:.8e}f" for v in a[i:i + 8]) for i in range(0, len(a), 8)]; out.append(f"static const float {name}[{len(a)}] = {{\n    " + ",\n    ".join(rows) + "\n};")


w, b = fold(f[0], f[1]); arr("tw_w0", w[:, 0]); arr("tw_b0", b)             # [out][row][time]
for k in range(4):
    j = 3 + k * 6; w, b = fold(f[j], f[j + 1]); arr(f"tw_dw{k + 1}", w[:, 0].transpose(1, 2, 0)); arr(f"tw_db{k + 1}", b)      # [row][time][channel]
    w, b = fold(f[j + 3], f[j + 4]); arr(f"tw_pw{k + 1}", w[:, :, 0, 0]); arr(f"tw_pb{k + 1}", b)                              # [out][in]
arr("tw_ow", net.o.weight.detach().numpy()); n = sum(p.numel() for p in net.parameters())
head = f"/* Written by tripwire/tools/detector/export41.py from {NAME}. Don't edit. {n} trained weights. */\n#pragma once\n\n#define TW_NET_NAME \"{NAME}\"\n#define TW_NET_LINE {LINE:.4f}f\n#define TW_NET_LINE_PAIR {PAIR:.4f}f\n\nstatic const float tw_ob = {net.o.bias.item():.8e}f;\n"
p = FW / "components/tw_net/tw_net_weights.h"; t = p.with_suffix(".new"); t.write_text(head + "\n".join(out) + "\n", encoding="ascii", newline="\n"); t.replace(p); print(f"{p}: {p.stat().st_size / 1e3:.0f} KB, {n} weights, line {LINE}")

blob = struct.pack("<II", 0x564E5754, len(CLIPS))                           # scores as the board takes them: every 16 spectra, no added noise
for c in CLIPS:
    x = np.load(c)[:16000 * 5].astype(np.int16); y = torch.tensor(x.astype(np.float32) / 32768.); z = []
    for i in range(0, len(y) - W2 + 1, HOP * 16):
        u = y[i:i + W2]; u = u - u.mean(); u = u / (u.std() + 1e-6)
        with torch.no_grad(): z.append(float(net(feat(u[None]))[0]))
    blob += struct.pack("<II", len(x), len(z)) + x.tobytes() + np.array(z, "<f4").tobytes(); print(f"{Path(c).name}: {len(x) / 16000:.1f} s, scores " + " ".join(f"{v:.1f}" for v in z))
p = FW / "components/tw_net/test/net_vectors.bin"; p.write_bytes(blob); print(f"{p}: {len(blob) / 1e3:.0f} KB")
