"""Print the readable text of web pages: page.py <chars> <url> ..."""
import sys, re, html, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
def g(u):
    try: t = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "dataset-search/1.0 (generic client)"}), timeout=40).read().decode("utf-8", "replace")
    except Exception as e: return u, "ERR " + str(e)[:100]
    t = re.sub(r"(?is)<(script|style|nav|footer|svg).*?</\1>", " ", t); return u, re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", t)))
if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        for u, t in ex.map(g, sys.argv[2:]): print("\n##", u, "\n", t[:int(sys.argv[1])])
