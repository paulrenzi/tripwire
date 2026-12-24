"""Does a net still hear the unheard fiber and racing clips once they echo? Nets are set to the same false-alarm rate on the same hours first.
   python -I -B echo41.py <net, e.g. wide_none_0>   (run the nets side by side)
Echo is a decaying noise tail (about 0.4 s to fade by 60 dB). "10 dB" means the echo is 10 dB below the direct sound: close by, or outdoors
near trees. "-2 dB" is a few feet away in a room."""
import sys; NAME = sys.argv[1]; sys.argv = ["fair41.py", "none", "2"]
from pathlib import Path
from scipy.signal import fftconvolve
exec(Path(__file__).with_name("fair41.py").read_text(encoding="utf-8").split("def take(")[0])
n, j = load(NAME, "runs41"); al = [scores([n], np.array(np.load(p, mmap_mode="r")))[0] for q in ORDER for k, p in enumerate([p for p in P6 if where(p) == q]) if k % 4 == 3]; H = sum(map(len, al)) / 7200; grid = np.quantile(np.concatenate(al), np.linspace(.9, 1, 4001))
rng = np.random.default_rng(1); get = lambda p: np.load(p).astype(np.float32); clips = {p.stem: get(p) for p in sorted((T / "npy4").glob("*.npy")) if p.name.startswith(("fiber__", "field__"))}; other = [get(p) for p in sorted((T / "npy5").glob("*__te__*.npy"))[::3]]
G = {"close": ("takeoff", "climbout", "closepass"), "away": ("994479",), "likely": ("likely",), "racers": ("race",)}
def wet(x, db):
    if db is None: return x
    t = np.arange(8000); h = rng.standard_normal(8000) * np.exp(-t / 900); h *= 10 ** (-db / 20) / np.sqrt((h ** 2).sum()); return (x + fftconvolve(x, h)[:len(x)]).astype(np.float32)
S = {db: {q: [scores([n], wet(x, db))[0] for _ in range(1 if db is None else 4)] for q, x in clips.items()} for db in (None, 10, 4, -2)}; O = {db: [scores([n], wet(x, db))[0].max() for x in other] for db in (None, 4)}
for goal in (.2, 1.):
    t = next((float(q) for q in grid if sum(calls(a, q) for a in al) / H <= goal), float(grid[-1])); print(f"{NAME} at {goal}/h over {H:.0f} h, line {t:.2f} | everyday sounds that set it off {np.mean(np.array(O[None]) > t):.1%}, with echo {np.mean(np.array(O[4]) > t):.1%}")
    for db in S: print(f"   echo {'none' if db is None else f'{db} dB':>6}: " + "  ".join(f"{g} {np.mean([np.mean(v > t) for q, r in S[db].items() if any(k in q for k in ks) and not (g == 'close' and 'mavic' in q) for v in r]):4.0%}" for g, ks in G.items()))
print(f"{time.time() - t0:.0f} s")
