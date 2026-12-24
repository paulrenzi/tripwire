"""Spectrograms (0-4 kHz, local average removed) of long clips, one row each, with time marks."""
import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.io import wavfile; from scipy.signal import stft; from scipy.ndimage import uniform_filter1d
from pathlib import Path
out = sys.argv[1]; F = [Path(p) for p in sys.argv[2:]]; fig, ax = plt.subplots(len(F), 1, figsize=(19, 3.6 * len(F)), squeeze=False)
for a, p in zip(ax[:, 0], F):
    fs, x = wavfile.read(p); f, t, Z = stft(x / 32768., fs, nperseg=1024, noverlap=512); L = 20 * np.log10(np.abs(Z[:257]) + 1e-7); D = L - uniform_filter1d(L, 33, axis=0)
    n = max(1, len(t) // 1800); D = D[:, :D.shape[1] // n * n].reshape(257, -1, n).mean(2); a.imshow(D, origin="lower", aspect="auto", extent=(0, t[-1], 0, 4), vmin=-3, vmax=12, cmap="magma"); a.set_title(p.stem, loc="left", fontsize=9); a.set_xticks(np.arange(0, t[-1], 10)); a.set_ylabel("kHz")
plt.tight_layout(); plt.savefig(out, dpi=60)
