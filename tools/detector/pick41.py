"""Which net goes on the board, and where its alarm line sits. Nets trained on every drone set (cnn41.py ... none <steps> <seed>).
   python -I -B pick41.py <false alarms an hour> [seed ...] [recipe]   (recipe: wide, the default, or echo)
Each net is scored on every outdoor hour it never trained on (its two held-out places, the held-out New York days, the sirens), then on the
fiber and racing clips no net has trained on. Alarms are counted as a person would: repeats within a minute are one."""
import sys; REC = sys.argv.pop() if sys.argv[-1].isalpha() else "wide"; RATES = [float(v) for v in sys.argv[1].split(",")]; SEEDS = [int(s) for s in sys.argv[2:]] or [0, 1, 2, 3]; sys.argv = ["fair41.py", "none", "2"]
import re; from pathlib import Path
exec(Path(__file__).with_name("fair41.py").read_text(encoding="utf-8").split("def take(")[0])
NY = sorted((T / "npy2").glob("ny__*.npy"), key=lambda p: p.stem[-16:]); day = lambda p: p.stem[-16:-8]; DAYS = sorted({day(p) for p in NY}); load_ = lambda p: np.load(p).astype(np.float32)
clips = [p for p in sorted((T / "npy4").glob("*.npy")) if p.name.startswith(("fiber__", "field__"))]; road = [p for p in sorted((T / "npy4").glob("elec__*background*.npy")) if "-ch1" in p.name and any(s in p.name for s in ("896a", "164", "782", "880"))]
for s in SEEDS:
    n, j = load(f"{REC}_none_{s}", "runs41"); DR = DAYS[s % 2::2]; rest = DAYS[1 - s % 2::2]; DC = rest[s // 2 % 2::2]; far = [ORDER[s * 2 % 9], ORDER[(s * 2 + 1) % 9]]
    out = {q: [scores([n], np.load(p, mmap_mode="r"))[0] for p in P6 if where(p) == q] for q in far} | {"NY days": [scores([n], np.load(p, mmap_mode="r"))[0] for p in NY if day(p) not in DR + DC]}; hrs = {q: sum(map(len, v)) / 7200 for q, v in out.items()}
    al = sum(out.values(), []); H = sum(hrs.values()); c = {p.stem.replace("__drone__", " "): scores([n], load_(p))[0] for p in clips}; r = [scores([n], load_(p))[0] for p in road]; grid = np.quantile(np.concatenate(al), np.linspace(.9, 1, 4001)); own = j["lines"]["strict"]
    print(f"\n=== {REC} seed {s}: {H:.0f} h never heard ({', '.join(f'{q} {h:.0f} h' for q, h in hrs.items())}); own strict line {own:.2f}")
    for goal in RATES + ["strict"]:
        t = own if goal == "strict" else next((float(g) for g in grid if sum(calls(a, g) for a in al) / H <= goal), float(grid[-1]))
        g = lambda k: np.mean([np.mean(v > t) for q, v in c.items() if k in q]); print(f"  {goal!s:>6} an hour, line {t:5.2f}: {sum(calls(a, t) for a in al) / H:.2f}/h (" + ", ".join(f"{q} {sum(calls(a, t) for a in v)}" for q, v in out.items()) + f") | sirens {sum(calls(a, t) for a in r)} | fiber sure " + " ".join(f"{q.split()[-1]} {np.mean(v > t):.0%}" for q, v in c.items() if "sure" in q) + f" | likely {g('likely'):.0%} | racers {g('race'):.0%} | mavic {g('mavic'):.0%}")
print(f"\n{time.time() - t0:.0f} s")
