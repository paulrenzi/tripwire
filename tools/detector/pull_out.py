"""Outdoor hours from new places, for the false-alarm problem.

Takes single recordings out of the big Zenodo zips by HTTP range, spread evenly over each zip,
turns them into 16 kHz mono and saves npy6/<place>__<name>.npy. The raw download is never kept.

  python pull_out.py plan            list what would be taken
  python pull_out.py pull [place..]  take it (skips what is already there)
"""
import csv, json, os, re, struct, subprocess, sys, threading, time, urllib.request, zipfile, zlib
import concurrent.futures as cf
import numpy as np
sys.path.insert(0, "C:/Users/paulm/tw-audio")
from rzip import R, UA

T = "C:/Users/paulm/tw-audio/"
OUT = T + "npy6/"
# place: (record, regex for the zip names, regex for the members, how many recordings to take)
PLACES = {
    "hawaii": (7078499, r"soundscape_data\.zip", r"\.(flac|wav)$", 200),       # about 5 min each
    "sierra": (7525805, r"soundscape_data\.zip", r"\.(flac|wav)$", 96),        # 10 min each
    "coffee": (7525349, r"soundscape_data\.zip", r"\.(flac|wav)$", 16),        # 1 h each
    "amazon": (7079124, r"soundscape_data\.zip", r"\.(flac|wav)$", 10),        # 1 h each
    "kenya": (10943500, r"soundscape_data\.zip", r"\.(flac|wav)$", 17),        # about 1 h each
    "newengland": (20038954, r"Recordings\.zip", r"\.(flac|wav)$", 96),        # 10 min each
    "westcoast": (10895837, r"recordings.*\.zip", r"\.(flac|wav)$", 192),      # 5 min each
    "drone16": (23613504, r"compressed\.zip", r"\.wav$", 273),                 # DJI Flip, one mic of 16
    "uavir": (15391924, r"\.zip", r"\.wav$", 200),                             # drone at known distances
}
lock = threading.Lock()


def record_files(rec):
    r = urllib.request.Request(f"https://zenodo.org/api/records/{rec}", headers=UA)
    return [(f["key"], f"https://zenodo.org/records/{rec}/files/{urllib.request.quote(f['key'])}?download=1", f["size"])
            for f in json.load(urllib.request.urlopen(r, timeout=60))["files"]]


def members(place):
    rec, zre, mre, want = PLACES[place]
    rows = []
    for key, url, size in record_files(rec):
        if not re.search(zre, key, re.I) or "Patch" in key:
            continue
        for i in zipfile.ZipFile(R(url)).infolist():
            if re.search(mre, i.filename, re.I) and "__MACOSX" not in i.filename:
                rows.append((key, url, i))
    return rows


def pick(place, rows):
    want = PLACES[place][3]
    if place == "drone16":  # one microphone per recording folder
        first = {}
        for r in sorted(rows, key=lambda r: r[2].filename):
            first.setdefault(os.path.dirname(r[2].filename), r)
        rows = list(first.values())
    rows = sorted(rows, key=lambda r: (r[0], r[2].filename))
    if len(rows) <= want:
        return rows
    return [rows[int((k + 0.5) * len(rows) / want)] for k in range(want)]


def fetch(place, row):
    key, url, i = row
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.splitext(i.filename)[0])[-110:]
    if place == "newengland":
        stem = re.sub(r"\W|Dataset|_Recordings|zip$", "", key) + "_" + stem
    dst = OUT + f"{place}__{stem}.npy"
    if os.path.exists(dst):
        return dst, 0
    end = i.header_offset + 30 + 8192 + i.compress_size
    for t in range(5):
        try:
            q = urllib.request.Request(url, headers={**UA, "Range": f"bytes={i.header_offset}-{end}"})
            d = urllib.request.urlopen(q, timeout=300).read()
            a, b = struct.unpack("<HH", d[26:30])
            raw = d[30 + a + b:30 + a + b + i.compress_size]
            d = raw if i.compress_type == 0 else zlib.decompress(raw, -15)
            if zlib.crc32(d) != i.CRC:
                raise ValueError("CRC")
            break
        except Exception:
            if t == 4:
                raise
            time.sleep(5 * 2 ** t)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       input=d, capture_output=True)
    x = np.frombuffer(r.stdout, np.int16)
    if len(x) < 16000 * 2:
        raise ValueError("too short: " + r.stderr.decode(errors="replace")[:200])
    np.save(dst + ".tmp.npy", x)
    os.replace(dst + ".tmp.npy", dst)
    return dst, len(x) / 16000


if __name__ == "__main__":
    mode, places = sys.argv[1], sys.argv[2:] or list(PLACES)
    os.makedirs(OUT, exist_ok=True)
    def plan(p):
        try:
            rows = members(p)
            return p, rows, pick(p, rows), None
        except Exception as e:
            return p, [], [], repr(e)
    with cf.ThreadPoolExecutor(4) as ex:
        plans = list(ex.map(plan, places))
    jobs = []
    for p, rows, got, err in plans:
        print(f"{p:<11} {len(rows):>6} recordings in the zip, taking {len(got):>4} = "
              f"{sum(r[2].compress_size for r in got) / 1e9:5.2f} GB to download {err or ''}", flush=True)
        if mode == "plan":
            for r in got[:2] + got[-1:]:
                print("     ", r[0][:40], "|", r[2].filename, round(r[2].file_size / 1e6, 1), "MB")
        jobs += [(p, r) for r in got]
    if mode != "pull":
        sys.exit()
    # take turns between places so every place has something early
    order, seen = [], {}
    for p, r in jobs:
        seen[p] = seen.get(p, 0) + 1
        order.append((seen[p] / max(1, sum(1 for q, _ in jobs if q == p)), p, r))
    order.sort(key=lambda t: (t[0], t[1]))
    done, bad, secs = {}, 0, {}
    log = open(T + "npy6_sources.csv", "a", newline="", encoding="utf-8")
    w = csv.writer(log)
    with cf.ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(fetch, p, r): (p, r) for _, p, r in order}
        for n, f in enumerate(cf.as_completed(futs), 1):
            p, r = futs[f]
            try:
                dst, s = f.result()
                done[p] = done.get(p, 0) + 1
                secs[p] = secs.get(p, 0) + s
                if s:
                    w.writerow([os.path.basename(dst), PLACES[p][0], r[0], r[2].filename, round(s)]); log.flush()
            except Exception as e:
                bad += 1
                print("FAILED", p, r[2].filename, repr(e)[:200], flush=True)
            if n % 50 == 0 or n == len(futs):
                print(f"{n}/{len(futs)} done, {bad} failed; new hours: "
                      + ", ".join(f"{k} {v / 3600:.1f}" for k, v in secs.items()), flush=True)
