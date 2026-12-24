"""More outdoor hours from NE US soundscapes (Zenodo 7079380, CC BY 4.0), spread over seasons and hours of the day -> npy2/ny__*.npy"""
import os, re, sys, struct, subprocess, time, zipfile, zlib, urllib.request, numpy as np, concurrent.futures as cf
sys.path.insert(0, "C:/Users/paulm/tw-audio"); from rzip import R, UA
T = "C:/Users/paulm/tw-audio/"; U = "https://zenodo.org/records/7079380/files/soundscape_data.zip?download=1"
have = {re.search(r"SSW_(\d+)", f).group(1) for f in os.listdir(T + "npy2") if f.startswith("ny__") and "SSW" in f}
I = sorted((i for i in zipfile.ZipFile(R(U)).infolist() if i.filename.endswith(".flac")), key=lambda i: i.filename)
free = [i for i in I if re.search(r"SSW_(\d+)", i.filename).group(1) not in have]; pickd = free[4::len(free) // 16][:16]
print(len(I), "hours in all; have", len(have), "; fetching", len(pickd), flush=True)
def one(i):
    n = os.path.basename(i.filename)[:-5]; f = T + "new/ne/more_" + n + ".flac"
    if not os.path.exists(f):
        for t in range(4):
            try:
                d = urllib.request.urlopen(urllib.request.Request(U, headers={**UA, "Range": f"bytes={i.header_offset}-{i.header_offset + 30 + 4096 + i.compress_size}"}), timeout=300).read(); break
            except Exception:
                if t == 3: raise
                time.sleep(4 * (t + 1))
        a, b = struct.unpack("<HH", d[26:30]); raw = d[30 + a + b:30 + a + b + i.compress_size]; d = raw if i.compress_type == 0 else zlib.decompress(raw, -15)
        if zlib.crc32(d) != i.CRC: return n + " CRC"
        open(f, "wb").write(d)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True); x = np.frombuffer(r.stdout, np.int16)
    np.save(T + "npy2/ny__zmore_" + n + ".npy", x); return f"{n} {len(x) / 16000 / 60:.0f} min"
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(one, pickd): print(r, flush=True)
