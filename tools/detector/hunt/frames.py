"""Contact sheet of one public DVIDS clip at one frame every N seconds between two times: <id> <start> <end> <every> ..."""
import sys, json, subprocess, urllib.request
from pathlib import Path
O = Path("C:/Users/paulm/tw-audio/new/dvids"); i, a, b, e = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); u = json.load(open(O / f"{i}.json", encoding="utf-8"))["url"]; n = int((b - a) / e) + 1; rows = -(-n // 8)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-user_agent", "dataset-search/1.0 (generic client)", "-ss", str(a), "-t", str(b - a), "-i", u, "-vf", f"fps=1/{e},scale=240:-1,tile=8x{rows}", "-frames:v", "1", "-an", str(O / f"{i}_{int(a)}.jpg")], check=True); print(i, a, b, "ok")
