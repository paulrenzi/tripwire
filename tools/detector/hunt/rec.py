"""Print Zenodo records: description, licence and files."""
import sys, json, re, html, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
def g(i):
    try: return i, json.load(urllib.request.urlopen(urllib.request.Request(f"https://zenodo.org/api/records/{i}", headers={"User-Agent": "dataset-search"}), timeout=50))
    except Exception as e: return i, str(e)
N = int(sys.argv[1])
with ThreadPoolExecutor(3) as ex:
    for i, r in ex.map(g, sys.argv[2:]):
        if isinstance(r, str): print("##", i, r); continue
        m = r["metadata"]; print("##", i, m["title"], "|", (m.get("license") or {}).get("id")); print("  ", re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", m.get("description", ""))))[:N])
        for f in r.get("files", [])[:30]: print(f"     {f['key'][:90]}  {f['size'] / 1e6:.1f} MB")
