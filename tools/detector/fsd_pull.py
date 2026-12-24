"""Openly licensed everyday sounds to replace ESC-50 in training: FSD50K clips marked CC0 or CC BY only -> npy5/fsd__<tr|te>__<class>__<id>.npy (16 kHz, 20 s at most).
   fsd_pull.py <tw-audio>      dev clips are for training, eval clips for testing (FSD50K keeps uploaders apart). Credits go to npy5/fsd_credits.csv.
Left out: anything titled or tagged as a drone, and any Freesound id that ESC-50 also uses, because ESC-50 is one of our tests."""
import sys, json, csv, time, subprocess, collections, urllib.request, urllib.error, numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R = Path(sys.argv[1]); M = R / "new/fsd/meta"; O = R / "npy5"; O.mkdir(exist_ok=True); URL = "https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/clips"
CAP = dict(Aircraft=300, Power_tool=200, Sawing=150, Drill=150, Engine=350, Motorcycle=250, Race_car_and_auto_racing=110, Idling=150, Accelerating_and_revving_and_vroom=150, Car_passing_by=200, Truck=130, Bus=100, Traffic_noise_and_roadway_noise=250, Boat_and_Water_vehicle=110, Train=150, Subway_and_metro_and_underground=60,
           Mechanical_fan=100, Mechanisms=200, Siren=120, Alarm=200, Vehicle_horn_and_car_horn_and_honking=100, Insect=350, Buzz=130, Cricket=230, Frog=90, Bird=250, Crow=60, Gull_and_seagull=50, Dog=100, Livestock_and_farm_animals_and_working_animals=120, Wind=400, Rain=200, Thunder=120, Stream=60, Ocean=60,
           Fireworks=120, Gunshot_and_gunfire=120, Explosion=120, Hammer=60, Speech=150, Shout=60, Crowd=80, Walk_and_footsteps=60, Toilet_flush=80, Respiratory_sounds=60, Church_bell=50, Whoosh_and_swoosh_and_swish=50, Squeak=60, Domestic_sounds_and_home_sounds=100, Music=200, Singing=50, Printer=40, Whispering=20)
esc = {p.name.split("-")[1] for p in (R / "npy").glob("esc__*.npy") if p.name.count("-") >= 3}; assert len(esc) > 1000, len(esc)
rng = np.random.default_rng(0); jobs = []; cred = []
for s, tag, share in (("dev", "tr", 1.), ("eval", "te", .35)):
    I = json.load(open(M / f"{s}_clips_info_FSD50K.json", encoding="utf-8")); L = {r["fname"]: r["labels"].split(",") for r in csv.DictReader(open(M / f"{s}.csv", encoding="utf-8"))}; by = collections.defaultdict(list); seen = set()
    for k, v in I.items():
        free = "publicdomain/zero" in v["license"] or "licenses/by/" in v["license"]; t = (v["title"] + " " + " ".join(v["tags"])).lower()
        if free and k in L and k not in esc and not any(w in t for w in ("drone", "quadcopter", "quadrocopter", "multirotor", "multicopter", " uav", "fpv")): [by[c].append(k) for c in L[k]]
    for c, n in CAP.items():
        ks = [k for k in sorted(by[c]) if k not in seen]; rng.shuffle(ks)
        for k in ks[:int(n * share)]: seen.add(k); jobs.append((s, tag, c, k)); cred.append((k, I[k]["title"], I[k]["uploader"], I[k]["license"]))
with open(O / "fsd_credits.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([("freesound id", "title", "by", "licence")] + cred)


def go(j):
    s, tag, c, k = j; d = O / f"fsd__{tag}__{c.replace('_', '')}__{k}.npy"
    if d.exists(): return "have"
    for a in range(5):
        try: b = urllib.request.urlopen(urllib.request.Request(f"{URL}/{s}/{k}.wav", headers={"User-Agent": "dataset-search/1.0"}), timeout=40).read(); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return "missing"
            time.sleep(8 * (a + 1) if e.code == 429 else 2)
        except Exception: time.sleep(2)
    else: return "failed"
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-t", "20", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], input=b, capture_output=True).stdout, np.int16)
    if len(x) < 4000 or np.abs(x.astype(int)).max() < 50: return "silent or short"
    np.save(O / (d.stem + ".new.npy"), x); (O / (d.stem + ".new.npy")).replace(d); return "ok"


t0 = time.time(); C = collections.Counter(); print(len(jobs), "clips to fetch", flush=True)
with ThreadPoolExecutor(12) as ex:
    for i, r in enumerate(ex.map(go, jobs), 1):
        C[r] += 1
        if i % 500 == 0: print(i, dict(C), f"{time.time() - t0:.0f} s", flush=True)
print("done", dict(C), f"{time.time() - t0:.0f} s")
