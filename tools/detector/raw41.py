"""Scores every wide net once on all the sound it never trained on, and keeps the score streams for rule tests (rules41.py).
   python -I -B raw41.py <part 0-2>        (three parts, side by side; pairs41.py reads them)
Every score is raw, before averaging. Writes cache/raw41_<net>.npz: one float32 array per recording, two scores a second."""
import sys; REC = "wide"; PART = int(sys.argv[1]); sys.argv = ["fair41.py", "none", "2"]
from pathlib import Path
exec(Path("C:/Users/paulm/tripwire/tools/detector/fair41.py").read_text(encoding="utf-8").split("def take(")[0])
clips = [p for p in sorted((T / "npy4").glob("*.npy")) if p.name.startswith(("fiber__", "field__"))]
road = [p for p in sorted((T / "npy4").glob("elec__*background*.npy")) if "-ch1" in p.name and any(s in p.name for s in ("896a", "164", "782", "880"))]
ten = sorted((T / "npy3").glob("rawfeb10*.npy"))
NY = sorted((T / "npy2").glob("ny__*.npy"), key=lambda p: p.stem[-16:]); day = lambda p: p.stem[-16:-8]; DAYS = sorted({day(p) for p in NY})
names = sorted(p.stem for p in (T / "runs41").glob(f"{REC}_*.json"))[PART::3]


@torch.no_grad()
def raw(n, x):
    x = np.resize(x, W2) if len(x) < W2 else x; y = torch.as_tensor(x, device=dev).float().unfold(0, W2, 8000); o = []
    for j in range(0, len(y), 1024): u = y[j:j + 1024]; u = u / (u.std(1, keepdim=True) + 1e-6); o.append(n(feat(u + 1e-4 * torch.randn_like(u))))
    return torch.cat(o).cpu().numpy()


for name in names:
    out = T / "cache" / f"raw41_{name}.npz"
    if out.exists(): print("have", name); continue
    s = int(name.rsplit("_", 1)[1]); n, j = load(name, "runs41"); DR = DAYS[s % 2::2]; rest = DAYS[1 - s % 2::2]; DC = rest[s // 2 % 2::2]
    far = (ORDER[s * 2 % 9], ORDER[(s * 2 + 1) % 9]); F_ = [p for p in P6 if where(p) in far] + [p for p in NY if day(p) not in DR + DC] + clips + road + (ten if "feb10" in name else [])
    d = {p.stem: raw(n, np.array(np.load(p, mmap_mode="r"))).astype(np.float32) for p in F_}; d["__line__"] = np.float32(j["lines"]["strict"]); np.savez(out, **d)
    print(f"{name}: {len(F_)} recordings, held-out {far}, {time.time() - t0:.0f} s", flush=True)
