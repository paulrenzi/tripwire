import sys, glob, os, numpy as np, torch, torch.nn as nn, torch.nn.functional as F, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.signal import spectrogram
src = open("C:/Users/paulm/tw-audio/cnn.py", encoding="utf-8").read()
FS = 16000; W2 = 32000; dev = "cuda"; g = globals()
a = src.index("win = torch.hann_window"); b = src.index("def cut("); exec(src[a:b], g)
a = src.index("@torch.no_grad()\ndef score"); b = src.index("events ="); exec(src[a:b], g)
net = Net().to(dev); net.load_state_dict(torch.load("C:/Users/paulm/tw-audio/cache/net_none_0_1.0.pt", weights_only=True)); net.eval()
fs = sorted(glob.glob("C:/Users/paulm/tw-audio/npy2/ny__zmore*.npy")); top = []
for i, p in enumerate(fs):
    x = np.load(p); s = score(x); k = int(s.argmax()); print(i, os.path.basename(p)[10:-4], "top score %.1f at %d s" % (s.max(), k // 2)); top.append((s.max(), i, x[max(0, k * 8000 - 160000):k * 8000 + 240000], k // 2))
fig, ax = plt.subplots(2, 3, figsize=(20, 10))
for a, (v, i, x, k) in zip(ax.flat, sorted(top, key=lambda t: -t[0])[:6]):
    f, t, S = spectrogram(x.astype(np.float32), FS, nperseg=2048, noverlap=1536); q = f < 4200; z = 10 * np.log10(S[q] + 1e-6)
    a.pcolormesh(t, f[q], z, vmin=np.percentile(z, 10), vmax=np.percentile(z, 99.7), shading="auto"); a.set_title(f"hour {i} {os.path.basename(fs[i])[10:-4]} at {k} s, score {v:.1f}", fontsize=11)
plt.tight_layout(); plt.savefig("C:/Users/paulm/tw-audio/pics/fired.png", dpi=55)
