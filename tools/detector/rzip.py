"""List or pull single members of a remote zip by HTTP range.  rzip.py list <url> | get <url> <outdir> <name>..."""
import io, os, sys, urllib.request, zipfile, concurrent.futures as cf
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (research script)"}
class R(io.RawIOBase):
    def __init__(s, u):
        s.u, s.p, s.b, s.o = u, 0, b"", 0
        r = urllib.request.urlopen(urllib.request.Request(u, headers={**UA, "Range": "bytes=0-0"}), timeout=60)
        s.n = int(r.headers["Content-Range"].split("/")[1])
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else s.p + o if w == 1 else s.n + o; return s.p
    def read(s, k=-1):
        if k < 0: k = s.n - s.p
        if k == 0 or s.p >= s.n: return b""
        if not (s.o <= s.p and s.p + k <= s.o + len(s.b)):
            e = min(s.n, s.p + max(k, 4 << 20)) - 1
            for t in range(4):
                try:
                    s.b = urllib.request.urlopen(urllib.request.Request(s.u, headers={**UA, "Range": f"bytes={s.p}-{e}"}), timeout=120).read(); break
                except Exception:
                    if t == 3: raise
            s.o = s.p
        d = s.b[s.p - s.o:s.p - s.o + k]; s.p += len(d); return d
if __name__ == "__main__":
    if sys.argv[1] == "list":
        for i in zipfile.ZipFile(R(sys.argv[2])).infolist():
            if not i.is_dir(): print(i.file_size, i.compress_size, i.filename)
    else:
        u, out, names = sys.argv[2], sys.argv[3], sys.argv[4:]
        def one(n):
            dst = os.path.join(out, os.path.basename(os.path.dirname(n)) + "__" + os.path.basename(n))
            if os.path.exists(dst): return dst, "have"
            with zipfile.ZipFile(R(u)).open(n) as f, open(dst + ".part", "wb") as g:
                while True:
                    d = f.read(1 << 20)
                    if not d: break
                    g.write(d)
            os.replace(dst + ".part", dst); return dst, os.path.getsize(dst)
        with cf.ThreadPoolExecutor(4) as ex:
            for r in ex.map(one, names): print(*r, flush=True)
