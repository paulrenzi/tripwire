"""Spectrograms of the loudest false alarms in the four worst recordings."""
import sys, numpy as np
src = open("C:/Users/paulm/tw-audio/step1/fair41.py", encoding="utf-8").read().split('if MODE == "preview"')[0]; sys.argv = ["fair41.py", "x", "40"]; exec(src)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
W = [("wide_feb10_0", "westcoast__Site_310_Rep_B"), ("wide_ariel_0", "coffee__NES_002_S01"), ("wide_dji_1", "newengland__SIMR_DatasetSIMR_Recordings_2510_19_01x_ACAD3101_20230705"), ("wide_dji_1", "hawaii__UHH_504_S02")]
fig, ax = plt.subplots(8, 1, figsize=(17, 26)); C = np.arange(120, 700, 2.)
for k, (w, f) in enumerate(W):
    n, j = load(w, "runs41"); L = j["lines"]["strict"]; p = [q for q in P6 if q.stem.startswith(f)][0]; x = np.load(p); s = scores([n], x)[0]; on = np.flatnonzero(s > L) / 2
    print(p.stem, f"{len(x) / FS:.0f} s, over the line {np.mean(s > L):.1%} of the time, first/last {on[0]:.0f}/{on[-1]:.0f} s, spread by minute:", np.bincount((on // 60).astype(int)).tolist())
    for m, t in enumerate([float(np.argmax(s)) / 2, float(np.median(on))]):
        a = int(max(0, t - 12) * FS); y = x[a:a + 26 * FS] / 32768.; S = np.abs(np.stack([np.fft.rfft(y[i:i + 4096] * np.hanning(4096)) for i in range(0, len(y) - 4096, 1024)], 1)); D = 20 * np.log10(S + 1e-7); D = D[:1025]; b = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 30, mode="edge"), np.ones(61) / 61, "valid"), 0, D); E = D - b
        A = ax[2 * k + m]; A.imshow(E, origin="lower", aspect="auto", extent=(a / FS, a / FS + len(y) / FS, 0, 4), vmin=-2, vmax=14, cmap="magma"); A.set_title(f"{p.stem[-46:]}  score {s.max():.1f}, line {L:.1f}", fontsize=9)
        d = np.clip(E.mean(1), 0, 15); sc = [np.mean([d[int(round(c * h / 3.90625))] for h in range(1, 6)]) for c in C]; print(f"   at {t:.0f} s: strongest hum {C[int(np.argmax(sc))]:.0f} Hz, strength {max(sc):.1f}, level {20 * np.log10(y.std() + 1e-9):.1f} dBFS")
plt.tight_layout(); plt.savefig("culprits.png", dpi=58)
