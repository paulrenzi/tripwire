"""All nets trained on every drone set, on the SAME outdoor hours: the quarter of each place's recordings that no net trained on.
   python -I -B common41.py <seed> [recipe]   (run the seeds side by side; each prints its row)
Fair between nets, but the places themselves aren't new to most of them, so read absolute false-alarm rates off pick41.py instead."""
import sys; S = int(sys.argv[1]); REC = sys.argv[2] if len(sys.argv) > 2 else "wide"; sys.argv = ["fair41.py", "none", "2"]
from pathlib import Path
exec(Path(__file__).with_name("fair41.py").read_text(encoding="utf-8").split("def take(")[0])
n, j = load(f"{REC}_none_{S}", "runs41"); al = {q: [scores([n], np.array(np.load(p, mmap_mode="r")))[0] for k, p in enumerate([p for p in P6 if where(p) == q]) if k % 4 == 3] for q in ORDER}
flat = sum(al.values(), []); H = sum(map(len, flat)) / 7200; c = {p.stem.replace("__drone__", " "): scores([n], np.load(p).astype(np.float32))[0] for p in sorted((T / "npy4").glob("*.npy")) if p.name.startswith(("fiber__", "field__"))}; grid = np.quantile(np.concatenate(flat), np.linspace(.9, 1, 4001)); g = lambda k, t: np.mean([np.mean(v > t) for q, v in c.items() if k in q])
for goal in (.1, .2, 1.): t = next((float(q) for q in grid if sum(calls(a, q) for a in flat) / H <= goal), float(grid[-1])); print(f"{REC} {S} at {goal}/h over {H:.0f} h, line {t:5.2f}: fiber sure " + " ".join(f"{q.split()[-1]} {np.mean(v > t):.0%}" for q, v in c.items() if "sure" in q) + f" | likely {g('likely', t):.0%} | racers {g('race', t):.0%} | mavic {g('mavic', t):.0%} | " + " ".join(f"{q[:6]} {sum(calls(a, t) for a in v)}" for q, v in al.items()))
