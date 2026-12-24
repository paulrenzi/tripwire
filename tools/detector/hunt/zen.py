"""Search Zenodo for open datasets: one line each with licence, size and title."""
import sys, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
def q(s):
    u = "https://zenodo.org/api/records?" + urllib.parse.urlencode({"q": s, "type": "dataset", "size": 25, "sort": "bestmatch"})
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "dataset-search"}), timeout=40))
        return s, [(h["id"], (h["metadata"].get("license") or {}).get("id", "?"), sum(f["size"] for f in h.get("files", [])) / 1e6, h["metadata"]["publication_date"], h["metadata"]["title"][:120]) for h in r["hits"]["hits"]]
    except Exception as e: return s, [("ERR", str(e)[:80], 0, "", "")]
seen = set()
with ThreadPoolExecutor(3) as ex:
    for s, v in ex.map(q, sys.argv[1:]):
        print("##", s)
        for h in v:
            if h[0] in seen: continue
            seen.add(h[0]); print(f"  {h[0]} | {h[1]} | {h[2]:.0f} MB | {h[3]} | {h[4]}")
