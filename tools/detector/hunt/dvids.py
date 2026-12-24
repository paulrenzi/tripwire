"""Fetch the sound track of public DVIDS video pages: page -> embedded mp4 -> 16 kHz wav (video deleted). Politely, one at a time per worker."""
import sys, re, html, subprocess, urllib.request, json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
O = Path(sys.argv[1]); O.mkdir(parents=True, exist_ok=True); H = {"User-Agent": "dataset-search/1.0 (generic client)"}
def one(i):
    w = O / f"{i}.wav"; j = O / f"{i}.json"
    if j.exists(): return json.load(open(j, encoding="utf-8"))
    try:
        r = urllib.request.urlopen(urllib.request.Request(f"https://www.dvidshub.net/video/{i}", headers=H), timeout=60); p = r.read().decode("utf-8", "replace")
        t = html.unescape((re.search(r'<title>(.*?)</title>', p, re.S) or [0, ""])[1]).strip(); d = html.unescape((re.search(r'<meta property="og:description" content="(.*?)"', p, re.S) or re.search(r'<meta name="description" content="(.*?)"', p, re.S) or [0, ""])[1])
        pd = "PUBLIC DOMAIN" in p.upper(); m = re.findall(r'https://[^" ]+?\.mp4', p); out = {"id": i, "title": t, "desc": d[:900], "public_domain": pd, "url": m[0] if m else None}
        if m:
            v = O / f"{i}.mp4"
            with urllib.request.urlopen(urllib.request.Request(m[0], headers=H), timeout=120) as a, open(v, "wb") as b:
                while c := a.read(1 << 20): b.write(c)
            out["mb"] = v.stat().st_size / 1e6; q = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,sample_rate:format=duration", "-of", "json", str(v)], capture_output=True, text=True); k = json.loads(q.stdout); out["dur"] = float(k["format"]["duration"]); out["audio"] = any(s["codec_type"] == "audio" for s in k["streams"])
            if out["audio"]: subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-vn", "-ac", "1", "-ar", "16000", str(w)], check=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-vf", "fps=1/4,scale=320:-1,tile=6x5", "-frames:v", "1", str(O / f"{i}.jpg")])
            v.unlink()
        json.dump(out, open(j, "w", encoding="utf-8")); return out
    except Exception as e: return {"id": i, "error": str(e)[:150]}
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex:
        for o in ex.map(one, sys.argv[2:]): print(o.get("id"), "|", o.get("title", "")[:110], "| PD" if o.get("public_domain") else "| ?", f"| {o.get('dur', 0):.0f}s audio={o.get('audio')} {o.get('mb', 0):.0f}MB", o.get("error", ""), "\n     ", o.get("desc", "")[:350].replace("\n", " "))
