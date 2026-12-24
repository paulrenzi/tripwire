"""Writes the board's net a second time in whole numbers (int16), for chips like the nRF52840 that do two small multiplies at once.
   python -I -B export_int41.py <tw-audio> <net name, e.g. wide_none_0> <tripwire-firmware>
Run it after export41.py, with the same net. Writes components/tw_net/tw_net_weights_int16.h.
Each layer's largest output is measured on ordinary recordings (never the fiber test clips) and given a quarter of headroom. Weight scales are
set per output channel so that the 32-bit sum can't overflow whatever the input is."""
import sys, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from pathlib import Path
T, NAME, FW = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); W2 = 32000; AMAX = 8191; FMAX = 12288; FQ = 4096.
src = Path(__file__).with_name("export41.py").read_text(encoding="utf-8"); ns = dict(nn=nn, torch=torch, F=F, FFT=1024, HOP=512); exec(src[src.index("class Net"):src.index("net = Net()")], ns)
net = ns["Net"](); net.load_state_dict(torch.load(T / "cache" / f"net41_{NAME}.pt", map_location="cpu", weights_only=True)); net.eval(); f = net.f


def fold(conv, bn): s = bn.weight / torch.sqrt(bn.running_var + bn.eps); return (conv.weight * s[:, None, None, None]).detach().numpy().astype(np.float64), (bn.bias - bn.running_mean * s).detach().numpy().astype(np.float64)


rng = np.random.default_rng(0); files = [p for d in ("npy", "npy2", "npy3", "npy4", "npy6") for p in sorted((T / d).glob("*.npy")) if "fiber" not in p.name and ".dist" not in p.name and ".tmp" not in p.name]
files = [files[i] for i in rng.permutation(len(files))[:400]]; X = []
for p in files:
    x = np.load(p, mmap_mode="r")
    for _ in range(4):
        if len(x) >= W2: a = int(rng.integers(0, len(x) - W2 + 1)); X.append(np.array(x[a:a + W2], dtype=np.float32))
X = torch.tensor(np.stack(X)); X = X - X.mean(1, keepdim=True); X = X / (X.std(1, keepdim=True) + 1e-6); relu = [i for i, m in enumerate(f) if isinstance(m, nn.ReLU)]; top = dict.fromkeys(relu, 0.)
with torch.no_grad():
    for j in range(0, len(X), 64):
        h = ns["feat"](X[j:j + 64])
        for i, m in enumerate(f):
            h = m(h)
            if i in top: top[i] = max(top[i], float(h.max()))
A = [AMAX / (top[i] * 1.25) for i in relu]                                 # whole numbers per unit, after each ReLU: stage 0, then depthwise and pointwise of stages 1-4
print(f"{len(X)} pieces of 2 s; largest outputs " + " ".join(f"{top[i]:.1f}" for i in relu)); out = []


def layer(w, b, ain, amax, aout):
    """w: [out, inputs]. Returns int16 weights, int32 biases and int32 multipliers: out = (sum + bias) * mult >> 32"""
    W = np.zeros(len(w)); wq = np.zeros(w.shape, np.int64); bq = np.zeros(len(w), np.int64); m = np.zeros(len(w), np.int64)
    for c in range(len(w)):
        big = max(np.abs(w[c]).max(), 1e-9); room = (2 ** 31 - 2 ** 16) / (np.abs(w[c]).sum() * amax + abs(b[c]) * ain + 1e-9); s = min(32767 / big, room, 2 ** 30 * 0 + 1e9)
        s = max(s, 2.1 * aout / ain)                                       # keeps the multiplier inside 31 bits
        wq[c] = np.rint(w[c] * s); bq[c] = int(np.rint(b[c] * s * ain)); m[c] = int(np.rint(2 ** 32 * aout / (s * ain)))
        assert np.abs(wq[c]).max() <= 32767 and np.abs(wq[c]).sum() * amax + abs(bq[c]) < 2 ** 31 and 0 < m[c] < 2 ** 31, (c, s)
    return wq, bq, m


def arr(name, a, ty):
    a = np.asarray(a).ravel(); per = 16 if ty == "int16_t" else 8; out.append(f"static const {ty} {name}[{len(a)}] = {{\n    " + ",\n    ".join(", ".join(str(int(v)) for v in a[i:i + per]) for i in range(0, len(a), per)) + "\n};")


w, b = fold(f[0], f[1]); wq, bq, m = layer(w[:, 0].reshape(16, 21), b, FQ, FMAX, A[0]); arr("tq_w0", np.pad(wq, ((0, 0), (0, 1))), "int16_t"); arr("tq_b0", bq, "int32_t"); arr("tq_m0", m, "int32_t"); ain = A[0]
for k in range(4):
    j = 3 + k * 6; w, b = fold(f[j], f[j + 1]); n = len(w); wq, bq, m = layer(w[:, 0].reshape(n, 15), b, ain, AMAX, A[1 + 2 * k]); wq = np.pad(wq, ((0, 0), (0, 1)))     # 15 taps and a zero: four groups of four
    arr(f"tq_dw{k + 1}", [[[wq[c, g], wq[c, g + 1], wq[c + 1, g], wq[c + 1, g + 1], wq[c, g + 2], wq[c, g + 3], wq[c + 1, g + 2], wq[c + 1, g + 3]] for c in range(0, n, 2)] for g in range(0, 16, 4)], "int16_t"); arr(f"tq_db{k + 1}", bq, "int32_t"); arr(f"tq_dm{k + 1}", m, "int32_t")
    w, b = fold(f[j + 3], f[j + 4]); wq, bq, m = layer(w[:, :, 0, 0], b, A[1 + 2 * k], AMAX, A[2 + 2 * k]); arr(f"tq_pw{k + 1}", wq, "int16_t"); arr(f"tq_pb{k + 1}", bq, "int32_t"); arr(f"tq_pm{k + 1}", m, "int32_t"); ain = A[2 + 2 * k]
p = FW / "components/tw_net/tw_net_weights_int16.h"; t = p.with_suffix(".new"); t.write_text(f"/* Written by tripwire/tools/detector/export_int41.py from {NAME}. Don't edit. */\n#pragma once\n\n#define TQ_MAX {AMAX}\nstatic const float tq_unit = {1 / ain:.8e}f;    /* one step of the last layer */\n" + "\n".join(out) + "\n", encoding="ascii", newline="\n"); t.replace(p); print(f"{p}: {p.stat().st_size / 1e3:.0f} KB")
