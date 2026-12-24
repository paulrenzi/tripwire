import sys, glob, os, numpy as np
from scipy.io import wavfile
from scipy.signal import stft
import warnings; warnings.filterwarnings("ignore")
D = sys.argv[1]
sr, x = wavfile.read(D + "/Calib_Scotland_ch5.wav"); print("dtype", x.dtype, "peak", np.abs(x).max())
for c in (3, 4, 5, 6):
    sr, x = wavfile.read(D + f"/Calib_Scotland_ch{c}.wav"); n = sr // 2; print("ch", c, [round(float(94 + 20 * np.log10(np.sqrt(np.mean(x[i:i + n].astype(float) ** 2)))), 1) for i in range(0, len(x) - n, n)])
def aw(f):
    f2 = np.maximum(f, 1) ** 2; return 20 * np.log10(12194**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2))) + 2.0
def lev(p):
    sr, x = wavfile.read(p); x = x.astype(float); n = sr // 8; f, t, Z = stft(x, sr, "hann", n, n // 2, boundary=None, padded=False, scaling="psd")
    w = 10 ** (aw(f) / 10); w[f < 80] = 0; return t, 94 + 10 * np.log10((np.abs(Z) ** 2 * w[:, None]).sum(0) * f[1])
for k in ("3p", "Fp", "Yn", "M3"):
    row = []
    for m in range(1, 10):
        v = [lev(p)[1] for p in sorted(glob.glob(D + f"/Ed_{k}_10_F15_*_M{m}.wav"))]; row.append((np.mean([a.max() for a in v]), np.mean([np.percentile(a, 5) for a in v])))
    print(k, "peak dBA M1..M9", [round(a, 1) for a, _ in row], "background", [round(b, 1) for _, b in row])
    for p in sorted(glob.glob(D + f"/Ed_{k}_10_H00_*_M5.wav")): print("   hover", os.path.basename(p), "median", round(np.median(lev(p)[1]), 1))
sr, x = wavfile.read(sorted(glob.glob(D + "/Ed_Fp_10_F15_*ev2_M5.wav"))[0]); t, L = lev(sorted(glob.glob(D + "/Ed_Fp_10_F15_*ev2_M5.wav"))[0]); i = L.argmax()
print("Fp pass, dBA every second:", [round(float(L[(t >= s) & (t < s + 1)].max()), 1) for s in range(int(t[-1]))])
s = x[max(0, int((t[i] - .5) * sr)):int((t[i] + .5) * sr)].astype(float); F = np.fft.rfftfreq(len(s), 1 / sr); S = np.abs(np.fft.rfft(s * np.hanning(len(s)))); o = np.argsort(S[(F > 80)])[::-1][:200]
pk = []; 
for q in o:
    f0 = F[F > 80][q]
    if all(abs(f0 - g) > 40 for g in pk): pk.append(f0)
print("Fp strongest tones near the pass (Hz):", [round(g) for g in pk[:8]])
