import os, glob, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.signal import spectrogram
d = "C:/Users/paulm/tw-audio/npy3/"
pick = []
for pat in ("rawfeb10__DJIMIC2__raw__Freeflightlow*fpv7*", "rawfeb10__DJIMIC2__raw__Freeflight30*fpv2*", "rawfeb10__RoeiIphone12MaxPro__raw__*3rd*", "feb10__DJImic2__drone__0*",
            "ariel__DJIMIC2__drone__4*", "ariel__GalaxyJ5__drone__8*", "ariel__GalaxyJ5__background__16*", "may27__GALAXY*__drone__17*",
            "may27__HUAWEI*__drone__8*", "may27__RedmiNote5__drone__20*", "may27__RedmiNote5__background__21*", "may27__HUAWEI*__background__22*"):
    g = sorted(glob.glob(d + pat)); print(pat, len(g)); pick += g[:1]
fig, ax = plt.subplots(4, 3, figsize=(20, 17))
for a, p in zip(ax.flat, pick):
    x = np.load(p).astype(np.float32)[: 16000 * 90]
    f, t, s = spectrogram(x, 16000, nperseg=2048, noverlap=1024)
    k = f < 4000; z = 10 * np.log10(s[k] + 1e-6); a.pcolormesh(t, f[k], z, vmin=np.percentile(z, 10), vmax=np.percentile(z, 99.7), shading="auto")
    a.set_title(os.path.basename(p)[:58], fontsize=10)
plt.tight_layout(); plt.savefig("C:/Users/paulm/tw-audio/pics/field.png", dpi=60)
