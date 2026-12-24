"""Stream one mic out of Lund's 12-channel 96 kHz wavs, straight from the remote zip, to 16 kHz int16 .npy."""
import sys, struct, zipfile, numpy as np
from scipy.signal import firwin
sys.path.insert(0, sys.argv[1]); from rzip import R
U = "https://vision.maths.lth.se/drone_sound/ljungbyhed_audio_dataset.zip"
def go(rec, out):
    with zipfile.ZipFile(R(U)).open(f"ljungbyhed_audio_dataset/{rec}/sound.wav") as f:
        h = f.read(12)
        while True:
            c = f.read(8); k, n = c[:4], struct.unpack("<I", c[4:])[0]
            if k == b"data": break
            d = f.read(n + (n & 1))
            if k == b"fmt ": tag, ch, sr, _, ba, bits = struct.unpack("<HHIIHH", d[:16])
        print(rec, "ch", ch, "sr", sr, "bits", bits, "tag", tag, "sec", round(n / ba / sr), flush=True)
        q = sr // 16000; taps = firwin(16 * q + 1, 7600, fs=sr); L = len(taps); tail = np.zeros(L - 1); outp = []; left = n; B = ba * q * 40000
        while left > 0:
            b = f.read(min(B, left)); left -= len(b)
            if not b: break
            m = np.frombuffer(b[:len(b) // ba * ba], np.uint8).reshape(-1, ba)
            w = bits // 8; s = m[:, :w].astype(np.int64)  # channel 0
            v = sum(s[:, i] << (8 * i) for i in range(w)); v = np.where(v >= 1 << (bits - 1), v - (1 << bits), v) / 2.0 ** (bits - 1) if tag != 3 else np.frombuffer(m[:, :4].tobytes(), "<f4").astype(float)
            x = np.concatenate([tail, v]); y = np.convolve(x, taps, "valid"); outp.append(y[::q].astype(np.float32)); tail = x[-(L - 1):]
        y = np.concatenate(outp); g = 0.5 / max(np.abs(y).max(), 1e-9)
        np.save(out + "/lund__" + rec + ".npy", (y * g * 32767).astype(np.int16)); print(rec, "saved", len(y) / 16000, "s  gain", g, flush=True)
go(sys.argv[2], sys.argv[3])
