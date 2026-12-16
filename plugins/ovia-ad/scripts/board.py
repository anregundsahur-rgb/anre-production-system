#!/usr/bin/env python3
"""board.py - the page behind /ovia-ad:board. Shows the ads on THIS computer in the browser. Standard library only, spends nothing.

  board.py                    start it if needed and open the page
  board.py name "Leo"         whose Asana batches to show
  board.py wait               wait until a name is typed on the page, then print it
  board.py asana FILE...      save what the Asana connector answered (its JSON, as it came) as that person's batches
  board.py stop               close it

It answers only to this computer (127.0.0.1), never serves the key file, and closes itself after two hours without a visitor.
"""
import contextlib, hashlib, json, os, re, subprocess, sys, threading, time, urllib.parse, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ads, desk, ovia
from desk import read, write, set_me, ask

PORTS, IDLE = desk.PORTS, 7200
KINDS = {".mp4": "video/mp4", ".png": "image/png", ".mp3": "audio/mpeg"}
DOLLAR = ovia.BATCH_CAP / 100
def build(): return hashlib.sha1(b"".join((Path(__file__).resolve().parent / n).read_bytes() for n in ("board.py", "board.html", "ovia.py", "desk.py", "ads.py", "ads.html")) + str(ovia.HOME.resolve()).encode()).hexdigest()[:12]
BUILD = build()

def batches():
    if not ovia.HOME.exists(): return []
    d = [f.parent for f in ovia.HOME.glob("*/batch.json") if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", f.parent.name)]
    return [p.name for p in sorted(d, key=lambda p: -max(x.stat().st_mtime for x in (p, p / "batch.json", p / "deliver", p / "takes") if x.exists()))]

def url(p): return "/file/" + urllib.parse.quote(p.relative_to(ovia.HOME).as_posix()) + f"?v={int(p.stat().st_mtime)}"

# ---------- name, Asana batches, marks ----------
lock = desk.lock
def same(a, b): return str(a).strip().lower() == str(b).strip().lower()
def asana():
    """The saved batches, only if they belong to the name on the page."""
    d, me = read("asana.json", {}), read("board.json", {}).get("name", "")
    return d if me and same(d.get("name", ""), me) else {}

FIELDS = {"status": "asana_status", "brief link": "brief_url", "format": "format", "brief type": "brief_type", "priority": "priority", "strategist": "strategist", "day started": "day_started",
          "day launched": "day_launched", "avatar": "avatar", "awareness level": "awareness", "batch #": "batch", "naming scheme": "naming_scheme"}
def tasks(x):
    """Every Asana task in the connector's answer, however it is wrapped."""
    if isinstance(x, str):
        with contextlib.suppress(ValueError):
            if x.lstrip()[:1] in "{[" and x.strip(): yield from tasks(json.loads(x))
    elif isinstance(x, list):
        for i in x: yield from tasks(i)
    elif isinstance(x, dict):
        if x.get("gid") and isinstance(x.get("custom_fields"), list): yield x
        else:
            for v in x.values(): yield from tasks(v)
def row(t):
    r = dict.fromkeys(FIELDS.values(), "")
    for f in t["custom_fields"]:
        k = FIELDS.get(str(f.get("name", "")).strip().lower())
        if k: r[k] = re.sub(r"^[^\w$(]+", "", str(f.get("display_value") or "")).strip()
    for k in ("day_started", "day_launched"): r[k] = r[k][:10]
    m = re.match(r"\s*BATCH\s*#?\s*(\d+)\s*[-:]*\s*", t.get("name", ""), re.I); r["batch"] = re.sub(r"\D", "", r["batch"]) or (m.group(1) if m else "")
    web = lambda u: u if str(u).startswith("https://") else ""
    sec = [(s.get("section") or {}).get("name", "") for s in t.get("memberships") or []]
    r.update(title=re.sub(r"_AI\s*$", "", t.get("name", "")[m.end() if m else 0:]).strip() or t.get("name", ""), gid=str(t["gid"]), assigned_on=str(t.get("created_at") or "")[:10], completed=bool(t.get("completed")),
             asana_url=web(t.get("permalink_url")), brief_url=web(r["brief_url"]), section=sec[0] if sec else "")
    return r
def save_asana(files):
    me = read("board.json", {}).get("name", "")
    if not me: raise ovia.Stop('No name yet. Run: name "THEIR NAME"')
    got = {}
    for f in files:
        t = Path(f).expanduser().read_text(encoding="utf-8", errors="replace"); a = min([i for i in (t.find("{"), t.find("[")) if i >= 0], default=-1)
        try: d = json.JSONDecoder().raw_decode(t[a:])[0] if a >= 0 else None
        except ValueError: d = None
        if d is None: raise ovia.Stop(f"{f} is not the connector's JSON. The old list was kept.")
        for x in tasks(d): got[str(x["gid"])] = row(x)
        if not got and '"data"' not in t and '\\"data\\"' not in t: raise ovia.Stop(f"No Asana tasks in {f}. Ask for the custom fields too. The old list was kept.")
    old = {r["gid"] for r in asana().get("ads", [])}; write("asana.json", {"name": me, "pulled": time.strftime("%Y-%m-%d %H:%M"), "ads": sorted(got.values(), key=lambda r: r["assigned_on"], reverse=True)})
    print(f"saved {len(got)} batches for {me}" + (f", {len(set(got) - old)} new" if old else ""))

def number(name):
    m = re.fullmatch(r"(?:B|BATCH)?[-_]?0*(\d+)", name, re.I); return m.group(1) if m else None
def auto(ad, v, mark):
    """Our status, worked out from what is really on this computer. Only Done and Launched are the editor's own mark."""
    if mark: return [mark["mark"], "b-done"]
    if (ad or {}).get("asana_status") == "Launched": return ["Launched in Asana", "b-gray"]
    if not v: return ["Not started", "b-gray"]
    if v.get("broken"): return ["Needs a look", "b-fail"]
    if v["busy"]: return ["Rendering", "b-run"]
    if v["open"]: return ["Revisions waiting", "b-new"]
    if v["files"]: return ["Ready to be reviewed", "b-prog"]
    for s, what in zip(v["steps"], ("Writing the script", "Making the characters", "Making the videos", "Joining the ad")):
        if not s[2]: return [what, "b-run"]
    return ["In production", "b-run"]
def board():
    """One row per ad: the Asana batches of this person, then the ads that are only on this computer."""
    a, marks, rows, used = asana(), read("board.json", {}).get("marks", {}), [], set(); mine = batches(); byn = {}
    for n in mine:
        if number(n): byn.setdefault(number(n), n)
    for ad in a.get("ads", []):
        f = byn.get(ad["batch"].lstrip("0")) if ad["batch"] else None; used.add(f); key = f or ("B" + ad["batch"] if ad["batch"] else "T" + ad["gid"])
        if any(r["key"] == key for r in rows): key, f = "T" + ad["gid"], None
        v = view(f, False) if f else None; rows.append({"kind": "assigned", "key": key, "folder": f or "", "ad": ad, "view": v, "mark": marks.get(key), "auto": auto(ad, v, marks.get(key))})
    for n in mine:
        if n not in used: v = view(n, False); rows.append({"kind": "own", "key": n, "folder": n, "ad": None, "view": v, "mark": marks.get(n), "auto": auto(None, v, marks.get(n))})
    return rows
def home():
    me, a, c = read("board.json", {}), asana(), ovia.db()
    try: day, month, total = (c.execute("SELECT COALESCE(SUM(est),0) FROM jobs WHERE at LIKE ?", (p + "%",)).fetchone()[0] for p in (time.strftime("%Y-%m-%d"), time.strftime("%Y-%m"), "")); clips = c.execute("SELECT COUNT(*) FROM jobs WHERE kind='take' AND state='done' AND at LIKE ?", (time.strftime("%Y-%m") + "%",)).fetchone()[0]
    finally: c.close()
    return {"name": me.get("name", ""), "pulled": a.get("pulled", ""), "listening": time.time() - waiting[0] < 5, "reading": time.time() - me.get("asked", 0) < 600 and not a, "rows": board(), "claude": desk.listening(), "presses": desk.last(), "chats": desk.chats(), "scripts": desk.scripts(), "swipe": swipe(), "credits": {"day": day, "month": month, "total": total, "clips": clips, "rate": DOLLAR}}
waiting, swiping = [0.0], {"at": 0, "v": None}
def swipe():
    """The phone app: is it open, and how many ads are in it. Looked up at most every 5 seconds."""
    if time.time() - swiping["at"] > 5: n = ads.load("ads.json", {"ads": []})["ads"]; swiping.update(at=time.time(), v={"link": ads.link(), "ads": len(n), "new": sum(1 for a in n if not ads.load("marks.json", {}).get(a["id"]))})
    return swiping["v"]
def title_of(r):
    a = r["ad"]
    return (a["naming_scheme"] or f"BATCH#{a['batch']}-{a['title']}" if a and a["batch"] else a["title"] if a else r["view"]["name"])[:110]
def start(d):
    """The buttons. Returns (press number, whether it is new)."""
    what, key = d.get("what"), str(d.get("key", ""))
    if not read("board.json", {}).get("name"): raise ovia.Stop("Type your name first.")
    if what == "pull": set_me(asked=time.time()); return desk.press("pull", "ASANA")
    if what == "round": return desk.press("round", "ADS")
    if what in ("batch", "fix"):
        r = next((r for r in board() if r["key"] == key), None)
        if not r: raise ovia.Stop("That batch is not on your page.")
        if what == "fix":
            if not (r["view"] and r["view"].get("open")): raise ovia.Stop("There is no open revision on it.")
            return desk.press("fix", key, title=title_of(r))
        if d.get("format") not in ovia.FORMATS: raise ovia.Stop("Pick Soap opera, Pixar or UGC.")
        return desk.press("batch", key, title=title_of(r), format=d["format"], brief=(r["ad"] or {}).get("brief_url", ""))
    s = desk.script(int(key)) if key.isdigit() else None
    if not s: raise ovia.Stop("That script is not here.")
    if what in ("change", "approve", "aside") and s["state"] != "review": raise ovia.Stop("You already answered that one.")
    if what == "change":
        note = str(d.get("note", "")).strip()[:2000]
        if not note: raise ovia.Stop("Write what should change.")
        return desk.press("change", key, note=note)
    if what == "aside": desk.set_script(int(key), state="aside"); return 0, True
    if what == "approve":
        if not same(s["person"], read("board.json", {}).get("name", "")): raise ovia.Stop(f"This script was written for {s['person']}. Change the name back first.")
        desk.set_script(int(key), state="approved"); return desk.press("upload", key)
    if what == "upload" and s["state"] in ("approved", "uploaded") and not s["asana"]: return desk.press("upload", key)
    if what == "make" and s["state"] == "uploaded": return desk.press("batch", "B" + s["batch"], title=(s["naming"] or f"BATCH#{s['batch']}-{s['title']}")[:110], format=s["format"], brief=s["brief"], script=s["id"])
    raise ovia.Stop("That button does not fit this script any more.")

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
                                     "err": (last["err"] or "") if last else "", "url": url(good) if good else None,
                                     "vers": [{"ver": r["ver"], "url": url(Path(r["out"]))} for r in c.execute("SELECT ver,out FROM jobs WHERE batch=? AND kind=? AND key=? AND state='done' ORDER BY ver", (name, kind, i["key"])) if Path(r["out"]).exists() and ovia.HOME in Path(r["out"]).parents] if full else []})
        ok = {}
        for w in ("script", "cast"):
            try: ok[w] = ovia.approved(name, w)
            except ovia.Stop: ok[w] = False
        files = [{"name": f.name, "url": url(f), "mb": round(f.stat().st_size / 1e6, 1)} for f in sorted((d / "deliver").glob("*.mp[34]"))]
        text = lambda n: (d / n).read_text(encoding="utf-8", errors="replace").strip() if (d / n).exists() else ""
        notes = [dict(r) for r in c.execute("SELECT id,key,text,at,done FROM notes WHERE batch=? ORDER BY id DESC", (name,))]
        used = ovia.spent(c, name); made = lambda k: sum(1 for x in groups[k] if x["url"])
        out = {"batch": name, "name": b.get("name") or name, "format": b["format"], "style": b.get("style", ""), "credits": used, "usd": round(used / DOLLAR, 2), "cap": ovia.cap_of(c, name),
               "busy": any(x["state"] in ("sending", "rendering") for g in groups.values() for x in g), "open": sum(1 for n in notes if not n["done"]), "files": len(files), "steps": [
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
            if path == "/api/home": return self.send(home())
            if path == "/api/wait": waiting[0] = time.time(); return self.send({"name": read("board.json", {}).get("name", "")})
            if path.startswith("/api/batch/"):
                r = next((r for r in board() if r["key"] == path[11:]), None)
                return self.send({**r, "view": view(r["folder"]) if r["folder"] else None}) if r else self.send({"error": "That batch is not on your board."}, code=404)
            if path == "/api/phone.svg":
                u = ads.link(); b = ads.code(u) if u else b""; return self.send(b, "image/svg+xml") if b else self.send({"error": "no code"}, code=404)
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
        if self.path == "/api/name":
            n = desk.good_name(d.get("name", ""))
            if not n: return self.send({"error": "Use only your name."}, code=400)
            set_me(name=n); start({"what": "pull"}); return self.send({"ok": 1})
        if self.path == "/api/start":
            try: n, new = start(d); return self.send({"ok": 1, "id": n, "new": new})
            except ovia.Stop as e: return self.send({"error": str(e)}, code=400)
        if self.path == "/api/swipe":
            try: ads.halt() if d.get("on") is False else ads.start(); swiping["at"] = 0; return self.send({"ok": 1})
            except (ovia.Stop, OSError) as e: return self.send({"error": str(e)}, code=400)
        if self.path == "/api/mark":
            if d.get("mark") not in ("", "Done", "Launched") or d.get("key") not in [r["key"] for r in board()]: return self.send({"error": "no such ad"}, code=404)
            with lock:
                me = read("board.json", {}); m = me.setdefault("marks", {}); m.pop(d["key"], None)
                if d["mark"]: m[d["key"]] = {"mark": d["mark"], "at": time.strftime("%Y-%m-%d")}
                write("board.json", me)
            return self.send({"ok": 1})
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

def running():
    """(port, build) of every page of this plugin that is up."""
    return [(p, r["ovia-board"]) for p in PORTS for r in [ask(p)] if isinstance(r, dict) and "ovia-board" in r]

def main(a):
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if a[:1] == ["--serve"]: return serve(int(a[1]))
    if a[:1] == ["name"]:
        n = desk.good_name(" ".join(a[1:]))
        if not n: print("STOP: give a name."); return 1
        set_me(name=n, asked=time.time()); print("name:", n); return 0
    if a[:1] == ["asana"]:
        try: save_asana(a[1:]); return 0
        except (ovia.Stop, OSError) as e: print("STOP:", e); return 1
    up = running()
    if a[:1] == ["wait"]:
        end = time.time() + 540
        while time.time() < end and up:
            r = ask(up[0][0], "/api/wait")
            if r is None: break
            if r.get("name"): print("name:", r["name"]); return 0
            time.sleep(1)
        print("no name yet"); return 0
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
    me, got = read("board.json", {}).get("name", ""), asana()
    print("name:", me or "not set"); print("asana:", "read " + got["pulled"] if got else "not read yet")
    if "--no-open" not in a and not webbrowser.open(link): print("Open that link in your browser.")
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
