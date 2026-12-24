"""Ground-filmed drones that are not fiber: test clips only, like the fiber ones, and never trained on.
Checked by ear-picture (the hum slides, it does not step between notes) and by the video frames at the same moment."""
import numpy as np
from pathlib import Path
from scipy.io import wavfile
T = Path("C:/Users/paulm/tw-audio"); O = T / "npy4"; G = "new/archive/01-ukraines-drone-games-07-08-2026.wav"; M = "new/archive/youtube-_JKWKfP4VU4.wav"
C = [(G, 3.3, 7.6, "field__race-a__drone__pass"), (G, 23.0, 27.0, "field__race-b__drone__pass"), (G, 229.2, 239.6, "field__race-c__drone__lap"), (G, 524.5, 533.0, "field__race-d__drone__lap"),
     (M, 183.7, 191.4, "field__mavic__drone__takeoff")]
for w, a, b, n in C:
    fs, x = wavfile.read(T / w); assert fs == 16000 and x.ndim == 1; x = x[int(a * fs):int(b * fs)]; np.save(O / f"{n}.npy", x); print(f"{n}  {len(x) / fs:.1f} s  level {20 * np.log10(x.std() / 32768):.1f} dBFS")
