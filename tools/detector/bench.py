"""Bench test for a listener board on USB: is the microphone working, and does the net hear a drone through it?

  python bench.py [seconds] [label]                 finds the board, records its microphone, shows its score live
  python bench.py [seconds] [label] --port COM7     the same on a named port
  python bench.py --file <log.txt>                  goes over a saved log again
  python bench.py --selftest <clip.npy>             checks this script without a board

Needs firmware built with CONFIG_TRIPWIRE_NET. Every run is kept in <tw-audio>/bench: the sound as a .wav, the board's text as a .txt.
The board's own scores are then compared with PyTorch's on the same sound. They should agree to about 0.1.
  Set TW_AUDIO to the tw-audio folder and TW_NET to the net's name if they aren't the defaults below."""
import base64, os, re, sys, time, wave
from pathlib import Path
import numpy as np

T = Path(os.environ.get("TW_AUDIO", "C:/Users/paulm/tw-audio")); FS, HOP = 16000, 512
SPL = 120.0 - 12.0                                                          # dB SPL of a full-scale sine in the 16-bit copy (sent at +12 dB)
AUDIO = re.compile(r"~A ([0-9a-f]{8}) ([A-Za-z0-9+/=]+)\s*$")
NET = re.compile(r"net: score=(-?[\d.]+) raw=(-?[\d.]+) line=(-?[\d.]+) alarm=(\d) ready=(\d) ms=(\d+) lost=(\d+) at=(\d+)")
LEVEL = re.compile(r"level: LAeq=(-?[\d.]+) dBA")
NAME = re.compile(r"net: (\S+), alarm line")


def find_port():
    from serial.tools import list_ports
    boards = [p for p in list_ports.comports() if p.vid == 0x303A or (p.vid == 0x2886 and p.pid in (0x0056, 0x8056))]     # Espressif USB, or a XIAO with its factory program
    if len(boards) != 1:
        sys.exit("No board found. Plug the detector in with a data cable." if not boards else "More than one board: name one with --port. " + ", ".join(p.device for p in boards))
    return boards[0].device


class Log:
    """Collects the board's text: sound blocks by number, scores, levels."""
    def __init__(s): s.blocks, s.net, s.level, s.alarms, s.text, s.name, s.bad = {}, [], [], 0, [], None, 0

    def take(s, line, live=False):
        m = AUDIO.search(line)
        if m:
            try: b = np.frombuffer(base64.b64decode(m[2], validate=True), "<i2")
            except ValueError: b = []
            if len(b) == HOP: s.blocks[int(m[1], 16)] = b
            else: s.bad += 1
        elif m := NET.search(line):
            r = dict(zip(("score", "raw", "line", "alarm", "ready", "ms", "lost", "at"), map(float, m.groups()))); s.net.append(r)
            if live:
                bar = "#" * int(np.clip((r["score"] - r["line"]) * 2 + 20, 0, 40)); db = s.level[-1] if s.level else 0
                print(f"\r{db:5.1f} dBA  score {r['score']:6.2f}  line {r['line']:5.2f}  |{bar:<40}| {'DRONE' if r['alarm'] else '     '}", end="", flush=True)
        elif m := LEVEL.search(line): s.level.append(float(m[1]))
        elif m := NAME.search(line): s.name = m[1]
        if "ALARM #" in line: s.alarms += 1


def record(port, seconds, stem):
    import serial
    log = Log(); buf = b""; raw = open(stem.with_suffix(".txt"), "wb")
    with serial.Serial(port, 115200, timeout=0.2) as p:
        p.dtr = True; t0 = time.time(); asked = 0.                          # opening the port can restart the board, so keep asking until sound comes
        try:
            while time.time() - t0 < seconds:
                if not log.blocks and time.time() - asked > 2: p.write(b"\r\naudio on\r\n"); asked = time.time()
                d = p.read(max(1, p.in_waiting)); raw.write(d); buf += d; *lines, buf = buf.split(b"\n")
                for q in lines: log.take(q.decode("utf-8", "replace").rstrip(), live=True)
                if not log.net and not log.blocks and time.time() - t0 > 12: print("\nThe board is on USB but says nothing about the net. Is it running the new firmware?"); break
        except KeyboardInterrupt: pass
        finally: p.write(b"audio off\r\n"); time.sleep(.2); raw.close()
    print(); return log


def sound(log):
    """The microphone's sound as one array, zeros where a block is missing. Also the first block's number and how many are missing."""
    if not log.blocks: return np.zeros(0, np.int16), 0, 0
    k = sorted(log.blocks); x = np.zeros((k[-1] - k[0] + 1, HOP), np.int16)
    for i in k: x[i - k[0]] = log.blocks[i]
    return x.ravel(), k[0], len(x) - len(k)


def rescore(log, x, first, name):
    """PyTorch's score for exactly the sound behind each of the board's scores."""
    import torch, torch.nn as nn, torch.nn.functional as F

    class Net(nn.Module):
        def __init__(s, c=(16, 24, 32, 48, 64)):
            super().__init__(); L = [nn.Conv2d(1, c[0], (7, 3), (2, 2), (3, 1), bias=False), nn.BatchNorm2d(c[0]), nn.ReLU()]
            for a, b, st in zip(c[:-1], c[1:], ((2, 1), (2, 2), (2, 1), (2, 2))): L += [nn.Conv2d(a, a, (5, 3), st, (2, 1), groups=a, bias=False), nn.BatchNorm2d(a), nn.ReLU(), nn.Conv2d(a, b, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU()]
            s.f = nn.Sequential(*L); s.d = nn.Dropout(.2); s.o = nn.Linear(c[-1] * 2, 1)
        def forward(s, x): h = s.f(x); return s.o(s.d(torch.cat([h.mean((2, 3)), h.amax((2, 3))], 1)))[:, 0]
    net = Net(); net.load_state_dict(torch.load(T / "cache" / f"net41_{name}.pt", map_location="cpu", weights_only=True)); net.eval(); win = torch.hann_window(1024); out = []
    for r in log.net:
        a = (int(r["at"]) - 61 - first) * HOP; b = a + 62 * HOP             # 61 spectra ending at block "at" need 62 blocks
        if a < 0 or b > len(x) or any(int(r["at"]) - j not in log.blocks for j in range(62)): continue
        u = torch.tensor(x[a:b].astype(np.float32)); u = u - u.mean(); u = u / (u.std() + 1e-6)
        with torch.no_grad():
            S = torch.stft(u[None], 1024, HOP, window=win, center=False, return_complex=True).abs().square()[:, 8:264]; L = 10 * torch.log10(S + 3.84e-6); m = F.avg_pool1d(F.pad(L.transpose(1, 2), (16, 16), mode="replicate"), 33, 1).transpose(1, 2)
            out.append((r["raw"], float(net(((L - m).clamp(-6, 15) / 5)[:, None])[0])))
    return np.array(out)


def report(log, stem):
    x, first, missing = sound(log); ok = True
    def say(good, text):
        nonlocal ok; ok &= good; print(("  ok    " if good else "  FAIL  ") + text)
    print("Microphone")
    if not len(x): print("  FAIL  no sound came over USB"); return False
    with wave.open(str(stem.with_suffix(".wav")), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes(x.tobytes())
    y = x.astype(float); ac = y - y.mean(); sec = [ac[i:i + FS].std() for i in range(0, max(1, len(ac) - FS + 1), FS)]; spl = 20 * np.log10(np.array(sec) * 2 ** .5 / 32768 + 1e-9) + SPL
    say(len(np.unique(x)) > 50, f"sound is live: {len(x) / FS:.0f} s, {len(np.unique(x))} different values" + ("" if len(np.unique(x)) > 50 else ". Check the wires"))
    say(missing <= len(x) / HOP * .01, f"{missing} of {len(x) // HOP} blocks missing on the way to the PC"); lost = log.net[-1]["lost"] - log.net[0]["lost"] if log.net else 0
    say(lost == 0, f"{lost:.0f} blocks lost inside the board"); clip = float(np.mean(np.abs(x.astype(int)) >= 32700)); say(clip < 1e-4, f"clipped {clip:.2%} of the time")
    if log.level: print(f"        level {min(log.level):.0f} to {max(log.level):.0f} dBA, median {np.median(log.level):.0f}")
    print(f"        quietest second {spl.min():.0f} dB, loudest {spl.max():.0f} dB")
    f = np.abs(np.fft.rfft(ac * np.hanning(len(ac)))) ** 2; hz = np.fft.rfftfreq(len(ac), 1 / FS); hum = sum(f[(hz > h - 2) & (hz < h + 2)].sum() for h in (60, 120, 180, 240)) / f[hz > 40].sum(); print(f"        mains hum is {hum:.0%} of the sound" + (": high, look at the wires and the USB supply" if hum > .3 else ""))
    print("Detector")
    if not log.net: print("  FAIL  the board sent no scores"); return False
    ms = [r["ms"] for r in log.net]; say(max(ms) < 250, f"the net takes {np.median(ms):.0f} ms, at most {max(ms):.0f} (it has 512)"); s = np.array([r["score"] for r in log.net if r["ready"]]); line = log.net[-1]["line"]
    if len(s): print(f"        score {s.min():.1f} to {s.max():.1f}, line {line:.2f}: over it {np.mean(s > line):.0%} of the time, {log.alarms} alarms")
    name = log.name or os.environ.get("TW_NET")
    if not name: h = next(iter(re.findall(r'TW_NET_NAME "(\w+)"', (Path(__file__).parents[3] / "tripwire-firmware/components/tw_net/tw_net_weights.h").read_text())), None) if (Path(__file__).parents[3] / "tripwire-firmware/components/tw_net/tw_net_weights.h").exists() else None; name = h
    if name and (T / "cache" / f"net41_{name}.pt").exists():
        c = rescore(log, x, first, name)
        if len(c): d = np.abs(c[:, 0] - c[:, 1]); say(np.median(d) < .15, f"board and PC agree on {len(c)} scores of {name}: typical gap {np.median(d):.3f}, worst {d.max():.3f}")
        else: print("        too little unbroken sound to compare the board with the PC")
    else: print(f"        no copy of the net {name} here to compare with")
    print(f"Saved {stem.with_suffix('.wav')}"); return ok


def selftest(clip):
    """A made-up log from a recording: right sound, right scores, one damaged line and one missing block."""
    x = np.load(clip)[:FS * 12].astype(np.int16); n = len(x) // HOP; log = Log(); name = os.environ.get("TW_NET", "wide_feb10_0"); log.take(f"I (900) audio: net: {name}, alarm line 1.00 (trained line 1.00)")
    full = Log(); full.blocks = {i + 1: x[i * HOP:(i + 1) * HOP] for i in range(n)}; full.net = [{"raw": 0., "at": k} for k in range(62, n + 1, 16)]; want = rescore(full, x, 1, name)[:, 1]
    for i in range(n):
        b = base64.b64encode(x[i * HOP:(i + 1) * HOP].tobytes()).decode()
        if i + 1 == 3: continue
        log.take(f"~A {i + 1:08x} " + (b[:-9] if i + 1 == 5 else b))
        if i + 1 >= 62 and (i + 1 - 62) % 16 == 0: v = want[(i + 1 - 62) // 16]; log.take(f"\x1b[0;32mI (1234) audio: net: score={v:.2f} raw={v:.2f} line=1.00 alarm=0 ready=1 ms=90 lost=0 at={i + 1}\x1b[0m")
    y, first, missing = sound(log); assert log.bad == 1 and first == 1 and missing == 2 and len(log.net) == len(want), (log.bad, first, missing, len(log.net), len(want))
    c = rescore(log, y, first, name); assert len(c) >= len(want) - 1 and np.abs(c[:, 0] - c[:, 1]).max() < .006, c; print(f"selftest passed: {len(want)} scores, {len(c)} compared, damaged and missing blocks seen"); report(log, Path(os.environ.get("TEMP", ".")) / "tw_bench_selftest")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest(a[a.index("--selftest") + 1]); sys.exit()
    if "--file" in a:
        p = Path(a[a.index("--file") + 1]); L = Log(); [L.take(q.rstrip()) for q in p.read_text("utf-8", "replace").split("\n")]; sys.exit(0 if report(L, p.with_name(p.stem + "_again")) else 1)
    port = a.pop(a.index("--port") + 1) if "--port" in a else None; a = [q for q in a if q != "--port"]; secs = float(a[0]) if a else 30; label = re.sub(r"\W+", "-", a[1]) if len(a) > 1 else "test"
    (T / "bench").mkdir(exist_ok=True); stem = T / "bench" / f"{time.strftime('%Y%m%d-%H%M%S')}_{label}"; port = port or find_port(); print(f"Recording {secs:.0f} s from {port}. Ctrl+C stops early."); sys.exit(0 if report(record(port, secs, stem), stem) else 1)
