"""Search Wikimedia Commons for video and audio files; print licence, length and title."""
import sys, json, urllib.request, urllib.parse, re
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
def q(s):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": s, "gsrnamespace": 6, "gsrlimit": 50, "prop": "videoinfo", "viprop": "url|size|extmetadata", "viextmetadatafilter": "LicenseShortName|Artist"})
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "dataset-search/1.0 (generic client)"}), timeout=40)); return s, list(r["query"]["pages"].values()) if "query" in r else str(r)[:300]
    except Exception as e: return s, str(e)
seen = set()
with ThreadPoolExecutor(2) as ex:
    for s, v in ex.map(q, sys.argv[1:]):
        print("##", s, v if isinstance(v, str) else len(v))
        if isinstance(v, str): continue
        for p in v:
            i = (p.get("videoinfo") or [{}])[0]
            if p["title"] in seen: continue
            seen.add(p["title"]); m = i.get("extmetadata", {}); print(f"  {i.get('duration', 0):6.0f}s | {m.get('LicenseShortName', {}).get('value')} | {p['title'][5:130]} | {re.sub('<[^>]+>', '', m.get('Artist', {}).get('value', ''))[:40]}")
