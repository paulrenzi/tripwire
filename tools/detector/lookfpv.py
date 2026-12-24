"""One spectrogram per FPV source, loudest 8 s, to see whether a drone is really there."""
import sys, numpy as np
from pathlib import Path
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = Path(sys.argv[1]); A = sorted((R / "npy").glob("*.npy")) + sorted((R / "npy2").glob("*.npy"))
K = [("5in Saarmets", "__fpv5"), ("7in 72", "__fpv_72"), ("7in 73", "__fpv_73"), ("4in Batear a", "4inch_resampled__20261215_155800"), ("4in Batear b", "4inch_resampled__20261215_160100"), ("5in Batear a", "5inch_resampled__20260415_192501"), ("5in Batear b", "5inch_resampled__20260415_192509"), ("DJI FPV", "djifpv"), ("ITU drone", "itu__drone__005"), ("NY hour", "ny__")]
fig, ax = plt.subplots(5, 2, figsize=(15, 17))
for a, (n, k) in zip(ax.flat, K):
    p = [q for q in A if k in q.name][0]; x = np.load(p).astype(float) / 32768; n8 = 8 * 16000; e = [np.mean(x[i:i + n8] ** 2) for i in range(0, max(1, len(x) - n8), 16000)]; i = int(np.argmax(e)) * 16000; y = x[i:i + n8]
    a.specgram(y, 1024, 16000, noverlap=512, cmap="magma", vmin=-150, vmax=-50); lv = [20 * np.log10(np.std(x[j:j + 16000]) + 1e-9) for j in range(0, len(x) - 16000, 16000)]
    a.set_title(f"{n}: {p.name[-40:-4]}  1-s level spread {np.percentile(lv, 95) - np.percentile(lv, 5):.0f} dB, clip {np.mean(np.abs(x) > .98 * np.abs(x).max()):.2%}", fontsize=9)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=65)
