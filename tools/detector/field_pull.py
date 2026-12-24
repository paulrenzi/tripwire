"""Pull the full-length labelled recordings of Zenodo 21935566 (CC BY 4.0), one range request per file.
field_pull.py <zip url> <outdir> <include regex> <exclude regex>"""
import os, re, struct, sys, time, urllib.request, zipfile, zlib, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rzip import R, UA
sys.stdout.reconfigure(encoding="utf-8")
url, out, inc, exc = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
infos = [i for i in zipfile.ZipFile(R(url)).infolist()
         if not i.is_dir() and re.search(inc, i.filename) and not re.search(exc, i.filename)]
print(len(infos), "files", round(sum(i.compress_size for i in infos) / 1e6), "MB to fetch", flush=True)
def one(i):
    parts = i.filename.split("/")[1:]
    name = "__".join(re.sub(r"[^A-Za-z0-9._()+-]+", "_", p) for p in parts)
    dst = os.path.join(out, name)
    if os.path.exists(dst) and os.path.getsize(dst) == i.file_size: return "have", name
    a, b = i.header_offset, i.header_offset + 30 + 4096 + i.compress_size
    for t in range(5):
        try:
            d = urllib.request.urlopen(urllib.request.Request(url, headers={**UA, "Range": f"bytes={a}-{b}"}), timeout=180).read()
            nl, el = struct.unpack("<HH", d[26:30]); s = 30 + nl + el
            raw = d[s:s + i.compress_size]
            data = raw if i.compress_type == 0 else zlib.decompress(raw, -15)
            if zlib.crc32(data) != i.CRC: raise ValueError("crc")
            open(dst + ".part", "wb").write(data); os.replace(dst + ".part", dst)
            return "ok", name
        except Exception as e:
            err = repr(e); time.sleep(3 * (t + 1))
    return "FAIL " + err[:80], name
t0 = time.time(); n = {}
with cf.ThreadPoolExecutor(6) as ex:
    for r, name in ex.map(one, infos):
        n[r] = n.get(r, 0) + 1
        if r.startswith("FAIL"): print(r, name, flush=True)
print(n, round(time.time() - t0), "s")
