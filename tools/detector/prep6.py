"""Held-out fiber-optic FPV test, cut from two public-domain DVIDS clips after checking the sound against the picture. Never train on these.
   prep6.py <tw-audio>  ->  npy4/fiber__<sure|likely>-<clip>__drone__<what>.npy, and prints the hum pitch of each piece"""
import sys, numpy as np
from pathlib import Path
from scipy.io import wavfile
R = Path(sys.argv[1]); O = R / "npy4"
CUT = [("sure", 994341, 131.0, 133.8, "takeoff"), ("sure", 994341, 152.0, 157.9, "faraway"), ("sure", 994341, 158.0, 165.9, "climbout"), ("sure", 994341, 166.0, 171.5, "closepass"), ("likely", 994481, 99.2, 108.9, "departure"), ("likely", 994481, 109.0, 115.5, "return")]
def comb(x, lo=150, hi=800):
    n = 16384; w = np.hanning(n); P = np.mean([np.abs(np.fft.rfft(x[i:i + n] * w, 4 * n)) ** 2 for i in range(0, len(x) - n + 1, n // 2)], 0); f1 = 16000 / 4 / n; L = 10 * np.log10(P + 1e-12); k = int(400 / f1); c = np.cumsum(np.r_[np.zeros(1), L]); i = np.arange(len(L)); a, b = np.maximum(i - k // 2, 0), np.minimum(i + k // 2, len(L)); D = L - (c[b] - c[a]) / (b - a)
    g = np.arange(lo, hi, .5); s = [np.mean([D[int(h * q / f1) - 6:int(h * q / f1) + 7].max() for h in range(1, int(3500 / q) + 1)]) - np.mean([D[int((h + .5) * q / f1) - 6:int((h + .5) * q / f1) + 7].max() for h in range(1, int(3500 / q))]) for q in g]; o = np.argsort(s)[::-1]; return g[o[0]], s[o[0]]
if __name__ == "__main__":
    for sure, i, a, b, what in CUT:
        fs, x = wavfile.read(R / f"new/dvids/{i}.wav"); assert fs == 16000 and x.dtype == np.int16; y = x[int(a * fs):int(b * fs)]; np.save(O / f"fiber__{sure}-{i}__drone__{what}.npy", y); z = y / 32768.
        print(f"{i} {what:10s} {sure:6s} {b - a:4.1f} s  hum per second: " + " ".join(f"{g:.0f}({s:.0f})" for g, s in (comb(z[k:k + 16384 + 8]) for k in range(0, len(z) - 16400, 16000))))
