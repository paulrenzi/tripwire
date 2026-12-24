"""Durations, rates and levels of the field recordings, per session and device; plus labels and the trial notes."""
import os, re, sys, glob, zipfile, collections, numpy as np
from scipy.io import wavfile
sys.stdout.reconfigure(encoding="utf-8")
d = "C:/Users/paulm/tw-audio/new/field/fpv"
rows = collections.defaultdict(list)
for p in sorted(glob.glob(d + "/*.wav")):
    n = os.path.basename(p)
    try: sr, x = wavfile.read(p)
    except Exception as e: print("BAD", n, repr(e)[:80]); continue
    ch = 1 if x.ndim == 1 else x.shape[1]
    x = x if x.ndim == 1 else x[:, 0]
    fs = 32768 if x.dtype == np.int16 else 2147483648 if x.dtype == np.int32 else 1
    y = x.astype(np.float32) / fs
    key = re.sub(r"__[^_]*?(background|drone)[^_]*?\.wav$|__Freeflight.*$", "", n)
    kind = "drone" if re.search(r"__drone", n) else "background" if "__background" in n else "raw"
    rows[(key, kind)].append((len(y) / sr, sr, ch, str(x.dtype), 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9), float((np.abs(y) > .99).mean())))
for k, v in rows.items():
    print(f"{k[0][:70]:70s} {k[1]:10s} n={len(v):3d} {sum(a[0] for a in v)/60:6.1f} min  sr={sorted({a[1] for a in v})} ch={sorted({a[2] for a in v})} {sorted({a[3] for a in v})} rms={min(a[4] for a in v):.0f}..{max(a[4] for a in v):.0f} clip>{sum(a[5]>.001 for a in v)}")
for p in glob.glob(d + "/*Labels*.txt"):
    t = open(p, "rb").read().decode("utf-8", "replace"); print("\n##", os.path.basename(p)); print(t[:900])
for p in glob.glob(d + "/*.docx"):
    x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
    print("\n## docx", os.path.basename(p)); print(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", x))[:3500])
