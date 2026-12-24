"""Salford flyovers -> dBA using their own calibration tones."""
import sys, glob, os, re, numpy as np
from scipy.io import wavfile
from scipy.signal import stft
D = sys.argv[1]
def rd(p):
    sr, x = wavfile.read(p); x = x[:, 0] if x.ndim > 1 else x
    return sr, x / (np.iinfo(x.dtype).max if x.dtype.kind == "i" else 1.0)
def aw(f):
    f2 = np.maximum(f, 1) ** 2
    return 20 * np.log10(12194**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2))) + 2.0
cal = {}
for p in sorted(glob.glob(D + "/Calib_*.wav")):
    sr, x = rd(p); f = np.fft.rfftfreq(len(x), 1 / sr); X = np.abs(np.fft.rfft(x * np.hanning(len(x)))); pk = f[X.argmax()]
    n = sr // 2; r = [np.sqrt(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n, n)]
    c = int(re.search(r"ch(\d+)", p)[1]); cal[c] = np.median(sorted(r)[-max(3, len(r) // 2):]); print(f"ch{c} sr {sr} {len(x)/sr:.1f}s tone {pk:.0f} Hz rms {20*np.log10(cal[c]):.1f} dBFS (min {20*np.log10(min(r)):.1f})")
res = {}
for p in sorted(glob.glob(D + "/Ed_*.wav")):
    b = os.path.basename(p)[:-4]; m = int(b.split("_M")[-1]); sr, x = rd(p); n = sr // 8
    f, t, Z = stft(x, sr, "hann", n, n // 2, boundary=None, padded=False, scaling="psd")
    w = 10 ** (aw(f) / 10); w[f < 80] = 0
    L = 10 * np.log10((np.abs(Z) ** 2 * w[:, None]).sum(0) * (f[1] - f[0]) / cal[m] ** 2) + 94
    k = "_".join(b.split("_")[:3]) + "_" + b.split("_")[3] + b.split("_")[4]; res.setdefault((k, m), []).append((np.percentile(L, 99.5), np.median(L), np.percentile(L, 5), len(x) / sr))
for (k, m), v in sorted(res.items()):
    if m in (1, 5, 9): a = np.mean(v, 0); print(f"{k} M{m} n={len(v)}  max {a[0]:.1f}  median {a[1]:.1f}  floor {a[2]:.1f} dBA  {a[3]:.0f}s")
