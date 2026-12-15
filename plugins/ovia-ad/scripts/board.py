#!/usr/bin/env python3
"""board.py - the page behind /ovia-ad:board. Shows the ads on THIS computer in the browser. Standard library only, spends nothing.

  board.py            start it if needed and open the page
  board.py stop       close it

It answers only to this computer (127.0.0.1), never serves the key file, and closes itself after two hours without a visitor.
"""
import hashlib, json, os, re, subprocess, sys, threading, time, urllib.parse, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ovia

PORTS, IDLE = range(8796, 8806), 7200
KINDS = {".mp4": "video/mp4", ".png": "image/png", ".mp3": "audio/mpeg"}
DOLLAR = ovia.BATCH_CAP / 100
def build(): return hashlib.sha1(b"".join((Path(__file__).resolve().parent / n).read_bytes() for n in ("board.py", "board.html", "ovia.py")) + str(ovia.HOME.resolve()).encode()).hexdigest()[:12]
BUILD = build()

def batches():
    if not ovia.HOME.exists(): return []
    d = [f.parent for f in ovia.HOME.glob("*/batch.json") if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", f.parent.name)]
    return [p.name for p in sorted(d, key=lambda p: -max(x.stat().st_mtime for x in (p, p / "batch.json", p / "deliver", p / "takes") if x.exists()))]

def url(p): return "/file/" + urllib.parse.quote(p.relative_to(ovia.HOME).as_posix()) + f"?v={int(p.stat().st_mtime)}"

def view(name, full=True):
    try: b = ovia.load(name)
    except ovia.Stop as e: return {"batch": name, "name": name, "broken": str(e)}
    c = ovia.db()
    try:
        d = ovia.folder(name); groups = {}
        for kind, items in (("cast", b["cast"]), ("take", b["takes"]), ("voice", b["narration"])):
            groups[kind] = []
            for i in items:
                last, good = ovia.latest(c, name, kind, i["key"]), ovia.newest(name, kind, i["key"])
                groups[kind].append({"key": i["key"], "seconds": i.get("seconds"), "state": last["state"] if last else "not made", "ver": last["ver"] if last else 0,
                                     "err": (last["err"] or "") if last else "", "url": url(good) if good else None})
        ok = {}
        for w in ("script", "cast"):
            try: ok[w] = ovia.approved(name, w)
            except ovia.Stop: ok[w] = False
        files = [{"name": f.name, "url": url(f), "mb": round(f.stat().st_size / 1e6, 1)} for f in sorted((d / "deliver").glob("*.mp[34]"))]
        text = lambda n: (d / n).read_text(encoding="utf-8", errors="replace").strip() if (d / n).exists() else ""
        notes = [dict(r) for r in c.execute("SELECT id,key,text,at,done FROM notes WHERE batch=? ORDER BY id DESC", (name,))]
        used = ovia.spent(c, name); made = lambda k: sum(1 for x in groups[k] if x["url"])
        out = {"batch": name, "name": b.get("name") or name, "format": b["format"], "style": b.get("style", ""), "credits": used, "usd": round(used / DOLLAR, 2), "cap": ovia.cap_of(c, name),
               "open": sum(1 for n in notes if not n["done"]), "files": len(files), "steps": [
                   ["Script", "Approved" if ok["script"] else "Waiting for your yes" if text("director_script.md") else "Being written" if text("script.txt") else "No script yet", ok["script"]],
                   ["Characters", f"{made('cast')} of {len(groups['cast'])} made" + (", approved" if ok["cast"] and groups["cast"] else ""), bool(ok["cast"] and groups["cast"])],
                   ["Videos", f"{made('take')} of {len(groups['take'])} made", bool(groups["take"]) and made("take") == len(groups["take"])],
                   ["Delivered", f"{len(files)} file" + ("" if len(files) == 1 else "s"), bool(files)]]}
        if full: out.update(groups, notes=notes, deliver=files, script=text("script.txt"), plan=text("director_script.md"))
        return out
    finally: c.close()

seen = [time.time()]

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, body, kind="application/json", code=200, extra=()):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def mine(self):     # other websites cannot reach it through a made-up name
        seen[0] = time.time(); port = self.server.server_port
        if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}"): return True
        self.close_connection = True; self.send({"error": "not allowed"}, code=403); return False
    def do_GET(self):
        if not self.mine(): return
        path = urllib.parse.unquote(self.path.split("?")[0])
        try:
            if path == "/": return self.send((Path(__file__).resolve().parent / "board.html").read_bytes(), "text/html; charset=utf-8")
            if path == "/api/ping": return self.send({"ovia-board": BUILD})
            if path == "/api/batches": return self.send({"batches": [view(n, False) for n in batches()], "home": str(ovia.HOME)})
            if path.startswith("/api/batch/"):
                n = path[11:]; return self.send(view(n)) if n in batches() else self.send({"error": "no such ad"}, code=404)
            if path.startswith("/file/"): return self.file(path[6:])
            self.send({"error": "not found"}, code=404)
        except (BrokenPipeError, ConnectionError): self.close_connection = True
    def file(self, rel):
        root, p = ovia.HOME.resolve(), (ovia.HOME / rel).resolve()
        parts = p.relative_to(root).parts if root in p.parents else ()
        if len(parts) != 3 or parts[1] not in ("cast", "takes", "deliver", "narration") or p.suffix not in KINDS or not p.is_file(): return self.send({"error": "not found"}, code=404)
        size = p.stat().st_size; a, z, code = 0, size - 1, 200
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1): a, z = int(m.group(1)), min(int(m.group(2) or size - 1), size - 1)
            else: a = max(0, size - int(m.group(2)))
            if a > z: return self.send(b"", KINDS[p.suffix], 416, [("Content-Range", f"bytes */{size}")])
            code = 206
        self.send_response(code); self.send_header("Content-Type", KINDS[p.suffix]); self.send_header("Content-Length", str(z - a + 1)); self.send_header("Accept-Ranges", "bytes"); self.send_header("X-Content-Type-Options", "nosniff")
        if code == 206: self.send_header("Content-Range", f"bytes {a}-{z}/{size}")
        self.end_headers(); left = z - a + 1
        with open(p, "rb") as f:
            f.seek(a)
            while left > 0:
                x = f.read(min(1 << 18, left))
                if not x: break
                self.wfile.write(x); left -= len(x)
    def do_POST(self):
        if not self.mine(): return
        self.close_connection = True
        if self.headers.get("X-Ovia") != "1": return self.send({"error": "not allowed"}, code=403)
        try: d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20000)) or b"{}")
        except ValueError: return self.send({"error": "bad request"}, code=400)
        if self.path == "/api/stop": self.send({"ok": 1}); threading.Thread(target=self.server.shutdown).start(); return
        if self.path not in ("/api/note", "/api/unnote") or d.get("batch") not in batches(): return self.send({"error": "no such ad"}, code=404)
        c = ovia.db()
        try:
            if self.path == "/api/unnote": c.execute("DELETE FROM notes WHERE id=? AND batch=? AND done=0", (d.get("id"), d["batch"])); return self.send({"ok": 1})
            text, b = str(d.get("text", "")).strip()[:2000], ovia.load(d["batch"])
            if not text: return self.send({"error": "Write your note first."}, code=400)
            if d.get("key") not in ["ALL"] + [x["key"] for x in b["cast"] + b["takes"] + b["narration"]]: return self.send({"error": "no such clip"}, code=400)
            c.execute("INSERT INTO notes(batch,key,text,at,done) VALUES(?,?,?,?,0)", (d["batch"], d["key"], text, ovia.now())); self.send({"ok": 1})
        except ovia.Stop as e: self.send({"error": str(e)}, code=400)
        finally: c.close()

class Server(ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = os.name != "nt"
    def handle_error(self, request, client): pass

def serve(port):
    try: s = Server(("127.0.0.1", port), H)
    except OSError: return 1
    def idle():
        while time.time() - seen[0] < IDLE: time.sleep(30)
        s.shutdown()
    threading.Thread(target=idle, daemon=True).start(); s.serve_forever(); return 0

def ask(port, path="/api/ping", data=None):
    r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, headers={"X-Ovia": "1"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=2) as f: return json.loads(f.read())
    except Exception: return None

def running():
    """(port, build) of every page of this plugin that is up."""
    return [(p, r["ovia-board"]) for p in PORTS for r in [ask(p)] if isinstance(r, dict) and "ovia-board" in r]

def main(a):
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if a[:1] == ["--serve"]: return serve(int(a[1]))
    up = running()
    if a[:1] == ["stop"]:
        for p, _ in up: ask(p, "/api/stop", b"{}")
        print("closed" if up else "it was not open"); return 0
    port = next((p for p, b in up if b == BUILD), None)
    if port is None:
        for p, _ in up: ask(p, "/api/stop", b"{}")      # left over from an older version of the plugin
        quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(Path.home()))
        quiet.update(creationflags=0x00000008 | 0x00000200 | 0x08000000) if os.name == "nt" else quiet.update(start_new_session=True)
        for p in PORTS:
            child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--serve", str(p)], **quiet)
            for _ in range(40):
                r = ask(p)
                if isinstance(r, dict) and r.get("ovia-board") == BUILD: port = p; break
                if child.poll() is not None: break
                time.sleep(0.25)
            if port: break
            if child.poll() is None: child.terminate()
        if port is None: print("STOP: the page could not start."); return 1
    link = f"http://localhost:{port}/"; print("board:", link)
    if "--no-open" not in a and not webbrowser.open(link): print("Open that link in your browser.")
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
