"""Pull the ground-level mics of every Salford flyover, plus the calibration tones and results sheet."""
import json, os, sys, urllib.request, concurrent.futures as cf
j = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
def go(f):
    p = os.path.join(out, f["name"])
    if not (os.path.exists(p) and os.path.getsize(p) == f["size"]):
        r = urllib.request.Request(f["download_url"], headers={"User-Agent": "Mozilla/5.0 (research script)"})
        open(p + ".part", "wb").write(urllib.request.urlopen(r, timeout=100).read()); os.replace(p + ".part", p)
    return f["size"]
with cf.ThreadPoolExecutor(8) as ex: s = list(ex.map(go, j["files"]))
print(len(s), "files", sum(s) / 1e6, "MB")
