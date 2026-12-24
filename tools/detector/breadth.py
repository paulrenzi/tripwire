import sys, glob, os, re, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from scipy.io import wavfile
from scipy.signal import resample_poly
src = open("C:/Users/paulm/tw-audio/cnn30.py", encoding="utf-8").read(); FS = 16000; W2 = 32000; dev = "cuda"; g = globals()
a = src.index("win = torch.hann_window"); b = src.index("def cut("); exec(src[a:b], g)
a = src.index("@torch.no_grad()\ndef score"); b = src.index("events ="); exec(src[a:b], g)
N = sorted(glob.glob("C:/Users/paulm/tw-audio/npy2/ny__*.npy"), key=lambda p: p[-20:]); day = lambda p: os.path.basename(p)[:-4][-16:-8]; D = sorted({day(p) for p in N})
clips = {}
for p in sorted(glob.glob("C:/Users/paulm/tw-audio/new/uav32/*.wav")):
    sr, x = wavfile.read(p); x = (x if x.ndim == 1 else x[:, 0]).astype(np.float32); x /= np.abs(x).max() + 1e-9; q = np.gcd(sr, FS); clips[os.path.basename(p)[:-4]] = resample_poly(x, FS // q, sr // q).astype(np.float32)
for who, sd in (("dji", 1), ("all_saarmets", 3), ("feb10", 0)):
    net = Net().to(dev); net.load_state_dict(torch.load(f"C:/Users/paulm/tw-audio/cache/net_{who}_{sd}_1.0.pt", weights_only=True)); net.eval()
    cal = D[1 - sd % 2::2][sd // 2 % 2::2]; line = max(score(np.load(p)).max() for p in N if day(p) in cal) + .1
    s = {k: score(x).max() for k, x in clips.items()}; print(f"{who}: line {line:.2f}; flagged {sum(v > line for v in s.values())} of {len(s)}; missed:", ", ".join(f"{k} {v:.1f}" for k, v in s.items() if v <= line))
print({k: round(len(x) / FS, 1) for k, x in list(clips.items())[:4]})
