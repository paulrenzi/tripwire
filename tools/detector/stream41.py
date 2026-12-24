"""Scores every wide net once on all the sound it never trained on, and keeps the score streams for rule tests (rules41.py).
   python -I -B stream41.py [recipe]
Writes cache/stream41_<net>.npz: one float32 array per recording, two scores a second."""
import sys; REC = sys.argv[1] if len(sys.argv) > 1 else "wide"; sys.argv = ["fair41.py", "none", "2"]
from pathlib import Path
exec(Path("C:/Users/paulm/tripwire/tools/detector/fair41.py").read_text(encoding="utf-8").split("def take(")[0])
clips = [p for p in sorted((T / "npy4").glob("*.npy")) if p.name.startswith(("fiber__", "field__"))]
road = [p for p in sorted((T / "npy4").glob("elec__*background*.npy")) if "-ch1" in p.name and any(s in p.name for s in ("896a", "164", "782", "880"))]
ten = sorted((T / "npy3").glob("rawfeb10*.npy"))
NY = sorted((T / "npy2").glob("ny__*.npy"), key=lambda p: p.stem[-16:]); day = lambda p: p.stem[-16:-8]; DAYS = sorted({day(p) for p in NY})
names = sorted(p.stem for p in (T / "runs41").glob(f"{REC}_*.json"))
for name in names:
    out = T / "cache" / f"stream41_{name}.npz"
    if out.exists(): print("have", name); continue
    s = int(name.rsplit("_", 1)[1]); n, j = load(name, "runs41"); DR = DAYS[s % 2::2]; rest = DAYS[1 - s % 2::2]; DC = rest[s // 2 % 2::2]
    far = (ORDER[s * 2 % 9], ORDER[(s * 2 + 1) % 9]); F_ = [p for p in P6 if where(p) in far] + [p for p in NY if day(p) not in DR + DC] + clips + road + (ten if "feb10" in name else [])
    d = {p.stem: scores([n], np.array(np.load(p, mmap_mode="r")))[0].astype(np.float32) for p in F_}; d["__line__"] = np.float32(j["lines"]["strict"]); np.savez(out, **d)
    print(f"{name}: {len(F_)} recordings, held-out {far}, {time.time() - t0:.0f} s", flush=True)
