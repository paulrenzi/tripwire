"""New fiber FPV test clips.  Kept in npy4_new until the training rerun ends, so every run in it is scored on the same tests."""
import numpy as np
from pathlib import Path
from scipy.io import wavfile
T = Path("C:/Users/paulm/tw-audio"); O = T / "npy4_new"; O.mkdir(exist_ok=True)
C = [("new/dvids/994479.wav", 140.0, 149.4, "fiber__sure-994479__drone__distant"),
     ("new/archive/ki2026.wav", 872.4, 877.2, "fiber__likely-ki2026a__drone__launch"),
     ("new/archive/ki2026.wav", 1061.0, 1063.5, "fiber__likely-ki2026b__drone__launch"),
     ("new/archive/ki2026.wav", 1369.5, 1373.0, "fiber__likely-ki2026c__drone__launch")]
for w, a, b, n in C:
    fs, x = wavfile.read(T / w); assert fs == 16000 and x.ndim == 1; x = x[int(a * fs):int(b * fs)]; np.save(O / f"{n}.npy", x); print(f"{n}  {len(x) / fs:.1f} s  level {20 * np.log10(x.std() / 32768):.1f} dBFS")
