#!/usr/bin/env python3
"""ads.py - the swipe app: winning US ads from the public Ad Library, on your phone. Yours alone, on your own computer. Standard library only.

  ads.py start                 open it on the Wi-Fi and print the phone link (the square code is on the page, under Swipe app)
  ads.py stop
  ads.py setup                 install the phone code maker and, if it works here, the speech reader
  ads.py queries               choose the searches of a round and write collect_now.js
  ads.py take                  read the list file from Downloads, write pick_input.txt
  ads.py fetch                 get the videos named in new_picks.json, their covers, picture strips and spoken words
  ads.py finish                put the sorted ads in the app
  ads.py show AD_ID            everything known about one ad

Only the ads of this app can be reached, and only with the private code that is made on this computer. No keys, scripts or batches are served.
"""
import glob, hmac, json, math, os, re, secrets, socket, subprocess, sys, threading, time, urllib.error, urllib.request
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk, ovia

S = Path(__file__).resolve().parent
A = ovia.HOME / "SwipeApp"; V = A / "videos"
PORTS = range(8810, 8816)
SEARCHES, MAX, CAP, SLOW = 12, 20, 20_000_000_000, 45      # searches and new ads a round, bytes of video in all, seconds for one file
MAKE = {"Talking Head": "talking", "Hybrid UGC": "hybrid", "UGC": "ugc", "Soap opera": "soap", "Pixar": "pixar"}
START = ["menopause weight gain story", "my husband menopause", "cortisol belly drink", "at my high school reunion", "my doctor laughed", "mother in law story", "he cheated on me", "my ex husband saw me",
         "caught my husband", "he left me for a younger woman", "she said I let myself go", "bloating drink women", "perimenopause bloating", "stubborn belly fat after 40", "nothing fit me anymore", "lost weight husband",
         "animated story about losing weight", "animated stomach explains bloating", "talking belly fat", "3D animation body explains weight loss", "I tried everything to lose weight", "I was the fat friend",
         "weight loss powder stick women over 40", "my doctor never told me this", "over 50 and finally lost the belly", "grandma tells the truth about"]
LOCK, BAD = threading.Lock(), {}
def load(n, d): return desk.read("SwipeApp/" + n, d)
def save(n, v): desk.write("SwipeApp/" + n, v)
def clean(x, n): return " ".join(str(x).split())[:n]
def stop(t): raise ovia.Stop(t)

def key():
    f = A / "key.txt"
    if not f.exists():
        V.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as h: h.write(secrets.token_urlsafe(18))
    return f.read_text().strip()
def address():
    """This computer on the Wi-Fi. Nothing is sent: a UDP socket only picks the way out."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("192.0.2.1", 9)); return s.getsockname()[0]
    except OSError: return "127.0.0.1"
    finally: s.close()
def python(): return str(ovia.venv_python()) if ovia.venv_python().exists() else sys.executable

# ---------- the app ----------
def feed():
    a, so, m, out = load("ads.json", {"at": 0, "ads": []}), load("sort.json", {}), load("marks.json", {}), []
    for x in a["ads"]:
        y = so.get(x["id"], {}); d = max(0, int((time.time() - x["start"]) / 86400)) if x.get("start") else None
        out.append({**{k: x.get(k) for k in ("id", "page", "copies", "text", "title", "cta", "site", "words", "w", "h", "dur")}, "days": d, "format": y.get("format", "Other"), "worth": y.get("worth", ""), "why": y.get("why", ""), "change": y.get("change", ""), "score": y.get("score", 0), "mark": m.get(x["id"], {})})
    out.sort(key=lambda x: -(x["score"] + 1.5 * min(x["copies"] or 1, 20))); return {"at": a["at"], "ads": out}
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"; save_as = ""
    def log_message(self, *a): pass
    def out(self, code, body=b"", typ="application/json", head=()):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", typ); self.send_header("Content-Length", str(len(body))); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Referrer-Policy", "no-referrer")
        for k, v in head: self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(body)
    def ok(self):
        ip = self.client_address[0]; n, t = BAD.get(ip, (0, 0))
        if n >= 20 and time.time() - t < 600: return False
        try: c = SimpleCookie(self.headers.get("Cookie", ""))
        except Exception: c = {}
        got = (c["k"].value if "k" in c else "") or parse_qs(urlparse(self.path).query).get("k", [""])[0]
        if hmac.compare_digest(got.encode(), key().encode()): return True
        if got: BAD[ip] = (n + 1, time.time())
        return False
    def do_GET(self):
        u = urlparse(self.path); p = u.path; self.save_as = ""
        if p == "/icon.png": return self.file(S / "ads-icon.png", "image/png")
        if p == "/api/ping": return self.out(200, {"ovia-ads": BUILD})
        if not self.ok(): return self.out(403, "Open this app with the private link from your computer.".encode(), "text/plain; charset=utf-8")
        if p == "/": return self.out(200, (S / "ads.html").read_bytes(), "text/html; charset=utf-8", [("Cache-Control", "no-store"), ("Set-Cookie", f"k={key()}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Strict"), ("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; frame-ancestors 'none'")])
        if p == "/manifest.json": return self.out(200, {"name": "Swipe", "short_name": "Swipe", "display": "standalone", "background_color": "#000000", "theme_color": "#000000", "start_url": "/?k=" + key(), "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png"}]}, "application/manifest+json")
        if p == "/api/feed": return self.out(200, {**feed(), "who": desk.me().get("name", "")}, head=[("Cache-Control", "no-store")])
        m = re.fullmatch(r"/v/(\d{5,25})\.(mp4|jpg)", p)
        if m:
            n = parse_qs(u.query).get("name", [""])[0]; self.save_as = n if re.fullmatch(r"[A-Za-z0-9-]{1,120}\.mp4", n) else ""
            return self.file(V / f"{m[1]}.{m[2]}", "video/mp4" if m[2] == "mp4" else "image/jpeg")
        self.out(404, {"error": "Not here."})
    do_HEAD = do_GET
    def file(self, path, typ):
        try: f = open(path, "rb")
        except OSError: return self.out(404, {"error": "Not here."})
        with f:
            n = os.fstat(f.fileno()).st_size; a, b, code = 0, n - 1, 200; r = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
            if r and (r[1] or r[2]):
                if r[1]: a, b = int(r[1]), min(int(r[2]), n - 1) if r[2] else n - 1
                else: a = max(0, n - int(r[2]))
                if a > b or a >= n: return self.out(416, b"", typ, [("Content-Range", f"bytes */{n}")])
                code = 206
            self.send_response(code); self.send_header("Content-Type", typ); self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(b - a + 1)); self.send_header("Cache-Control", "private, max-age=86400"); self.send_header("X-Content-Type-Options", "nosniff")
            if self.save_as: self.send_header("Content-Disposition", f'attachment; filename="{self.save_as}"')
            if code == 206: self.send_header("Content-Range", f"bytes {a}-{b}/{n}")
            self.end_headers()
            if self.command == "HEAD": return
            f.seek(a); left = b - a + 1
            try:
                while left > 0:
                    c = f.read(min(1 << 18, left))
                    if not c: break
                    self.wfile.write(c); left -= len(c)
            except (BrokenPipeError, ConnectionError): self.close_connection = True
    def do_POST(self):
        self.close_connection = True
        if self.path == "/api/stop" and self.client_address[0] == "127.0.0.1" and self.headers.get("X-Ovia") == "1": self.out(200, {"ok": 1}); threading.Thread(target=self.server.shutdown).start(); return
        if not self.ok() or urlparse(self.headers.get("Origin", "")).netloc != self.headers.get("Host") or self.headers.get("Content-Type", "").split(";")[0] != "application/json": return self.out(403, {"error": "Not allowed."})
        try: b = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 10000)))
        except ValueError: b = None
        if not isinstance(b, dict): return self.out(400, {"error": "Could not read that."})
        if self.path == "/api/round":
            desk.press("round", "ADS"); return self.out(200, {"ok": True, "say": "Claude is finding new ads. Look again in about 15 minutes." if desk.listening() != "no" else "It waits for Claude. On your computer, type /ovia-ad:run in Claude."})
        ad = next((x for x in load("ads.json", {"ads": []})["ads"] if x["id"] == str(b.get("id", ""))), None)
        if not ad: return self.out(404, {"error": "That ad is not here any more."})
        with LOCK:
            m = load("marks.json", {}); r = m.setdefault(ad["id"], {})
            if self.path == "/api/mark" and b.get("what") in ("saved", "hidden", "liked"): r[b["what"]] = bool(b.get("on"))
            elif self.path in ("/api/make", "/api/ref"):
                fmt, note = b.get("format"), str(b.get("note", ""))[:1000].strip()
                if fmt not in MAKE: return self.out(400, {"error": "Pick a type."})
                if not desk.me().get("name"): return self.out(400, {"error": "Type your name on the page on your computer first."})
                if self.path == "/api/make":
                    if r.get("made"): return self.out(409, {"error": "Already sent."})
                    desk.press("write", ad["id"], format=MAKE[fmt], note=note); r["made"] = ovia.now()
                r.update(ref=fmt, note=note)
            else: return self.out(404, {"error": "Not here."})
            save("marks.json", m)
        self.out(200, {"ok": True, "mark": r})

class Server(ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = os.name != "nt"
    def handle_error(self, request, client): pass
def build():
    import hashlib; return hashlib.sha1(b"".join((S / n).read_bytes() for n in ("ads.py", "ads.html", "desk.py")) + str(ovia.HOME.resolve()).encode()).hexdigest()[:12]
BUILD = build()
def running(): return [(p, r["ovia-ads"]) for p in PORTS for r in [desk.ask(p)] if isinstance(r, dict) and "ovia-ads" in r]
def link():
    p = next((p for p, b in running() if b == BUILD), None); return f"http://{address()}:{p}/?k={key()}" if p else ""
def code(url):
    """The square code for the phone camera, as a picture. Empty when its maker is not installed."""
    r = subprocess.run([python(), "-c", "import io,sys,segno;b=io.BytesIO();segno.make(sys.argv[1]).save(b,kind='svg',scale=6,border=3,light='white');sys.stdout.buffer.write(b.getvalue())", url], capture_output=True); return r.stdout if r.returncode == 0 else b""
def start():
    up = running(); key(); V.mkdir(parents=True, exist_ok=True)
    if any(b == BUILD for _, b in up): return link()
    for p, _ in up: desk.ask(p, "/api/stop", b"{}")
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(Path.home()))
    quiet.update(creationflags=0x00000008 | 0x00000200 | 0x08000000) if os.name == "nt" else quiet.update(start_new_session=True)
    for p in PORTS:
        child = subprocess.Popen([sys.executable, str(S / "ads.py"), "--serve", str(p)], **quiet)
        for _ in range(40):
            r = desk.ask(p)
            if isinstance(r, dict) and r.get("ovia-ads") == BUILD: return link()
            if child.poll() is not None: break
            time.sleep(0.25)
        if child.poll() is None: child.terminate()
    stop("The swipe app could not start.")
def halt():
    up = running(); [desk.ask(p, "/api/stop", b"{}") for p, _ in up]; return bool(up)

# ---------- a research round ----------
same = lambda a: re.sub(r"[^a-z0-9]", "", (a["page"] + a["text"][:80]).lower())
def liked():
    m, a, so = load("marks.json", {}), {x["id"]: x for x in load("ads.json", {"ads": []})["ads"]}, load("sort.json", {})
    return [(a[i], so.get(i, {}), bool(k.get("liked"))) for i, k in m.items() if i in a and not k.get("hidden") and (k.get("liked") or k.get("saved") or k.get("ref"))]
def queries():
    r = load("round.json", {})
    if r.get("started") and not r.get("done") and time.time() - r["started"] < 2400: stop("The round before this one is still running.")
    q = load("queries.json", {}) or {k: {"at": 0} for k in START}; raw = {a["page"]: a.get("page_id", "") for a in load("raw.json", {"ads": []})["ads"]}
    for a, _, _ in liked():
        if a["page"].strip(): q.setdefault("page|" + a["page"], {"at": 0})["id"] = raw.get(a["page"], "")
    old = lambda k: q[k].get("at", 0); mine = sorted((k for k in q if k.startswith("page|") or q[k].get("like")), key=old)[:SEARCHES * 2 // 3]      # two in three from what this person liked, the rest new ground
    now = mine + [k for k in sorted(q, key=old) if k not in mine and not k.startswith("page|")][:SEARCHES - len(mine)]
    for k in now: q[k]["at"] = int(time.time())
    save("queries.json", q); (A / "collect_now.js").write_text((S / "collect.js").read_text(encoding="utf-8").replace("__QUERIES__", json.dumps([f"page:{q[k].get('id', '')}|{k[5:]}" if k.startswith("page|") else k for k in now])), encoding="utf-8")
    save("round.json", {"started": time.time(), "queries": now}); print(f"{len(now)} searches ready in {A / 'collect_now.js'}. Pick up to {MAX} ads this round.")
def take():
    r = load("round.json", {}); fs = [f for f in glob.glob(str(Path.home() / "Downloads" / "topads_raw*.json")) if os.path.getmtime(f) > r.get("started", 9e12)]
    if not fs: stop("No new list file in Downloads. Did the search in Chrome finish?")
    try: src = json.loads(Path(max(fs, key=os.path.getmtime)).read_text(encoding="utf-8"))
    except ValueError: stop("The list file could not be read.")
    raw, marks, so, offered = load("raw.json", {"ads": []}), load("marks.json", {}), load("sort.json", {}), load("offered.json", {}); have = {a["id"]: a for a in raw["ads"]}; ads = load("ads.json", {"ads": []})["ads"]
    ids = {a["id"] for a in ads} | set(marks) | {i for i, n in offered.items() if n >= 2}; keys = {same(have[i]) for i in ids if i in have and have[i]["text"]}; pages = {a["page"] for a, _, _ in liked()}; new = []
    for a in src.get("ads", []):
        if not (isinstance(a, dict) and re.fullmatch(r"\d{5,25}", str(a.get("id", "")))): continue
        try: a = {"id": str(a["id"]), "text": str(a.get("text", ""))[:1500], **{k: clean(a.get(k, ""), n) for k, n in (("page", 120), ("page_id", 25), ("query", 140), ("title", 300), ("cta", 40), ("site", 120), ("sd", 2000), ("hd", 2000))}, **{k: int(a.get(k) or 0) for k in ("start", "copies", "rank", "seen")}}
        except (TypeError, ValueError): continue
        if a["id"] in ids or (a["text"] and same(a) in keys) or re.search(r"ovia(essentials)?\b", (a["site"] + " " + a["page"]).lower()): continue
        if a["page"] not in pages and (re.search(r"watch|install|download|listen|play|read more", a["cta"].lower()) or re.search(r"play\.google|apps\.apple|drama|novel", (a["site"] + " " + a["page"]).lower())): continue      # apps that sell episodes
        a["days"] = int((time.time() - a["start"]) / 86400) if a["start"] else 0
        if a["days"] < 7 and a["copies"] < 3: continue      # not proven yet: a winner runs long or is copied
        a["win"] = 12 * math.log2(1 + min(a["copies"], 40)) + 8 * math.log2(1 + min(a["days"], 200) / 7) + max(0, 30 - a["rank"]) / 2 + 5 * a["seen"] + 25 * (a["page"] in pages); new.append(a)
    new.sort(key=lambda a: -a["win"]); n, top = {}, []
    for a in new:
        n[a["page"]] = n.get(a["page"], 0) + 1
        if n[a["page"]] <= 8 and len(top) < 60: top.append(a)
    raw["ads"] = [a for a in raw["ads"] if a["id"] not in {x["id"] for x in top}] + top; raw["at"] = src.get("at"); save("raw.json", raw); save("candidates.json", [a["id"] for a in top])
    t = ["LIKED (L) OR SAVED (S), newest first. Find more like these."] + [f"{'L' if l else 'S'} | {a['page']} | {y.get('format', '')} | {y.get('why', '')} | {clean(a['text'], 160)}" for a, y, l in liked()[::-1][:25]]
    t += ["", "DISLIKED. Leave out ads much like these."] + [f"{a['page']} | {so.get(a['id'], {}).get('why', '')}" for a in [x for x in ads if marks.get(x["id"], {}).get("hidden")][-25:]]
    (A / "taste.txt").write_text("\n".join(t), encoding="utf-8")
    (A / "pick_input.txt").write_text("\n".join(f"{a['id']} | {a['page']} | {a['copies']} copies | {a['days']}d | search: {a['query']} | {clean(a['text'] or a['title'], 330)}" for a in top), encoding="utf-8")
    print(f"{len(src.get('ads', []))} ads read, {len(new)} new and proven, best {len(top)} in {A / 'pick_input.txt'}. Their taste: {A / 'taste.txt'}")
def get(url, out, limit):
    h = urlparse(url)
    if h.scheme != "https" or not (h.hostname or "").endswith(".fbcdn.net"): return False
    part = out.with_suffix(".part"); t0, got = time.time(), 0
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            if not (urlparse(r.geturl()).hostname or "").endswith(".fbcdn.net") or not r.headers.get("Content-Type", "").startswith("video/") or int(r.headers.get("Content-Length") or 0) > limit: return False
            with open(part, "wb") as f:
                while True:
                    b = r.read(1 << 18)
                    if not b: break
                    got += len(b)
                    if time.time() - t0 > SLOW: raise TimeoutError("slow")
                    if got > limit: return False
                    f.write(b)
        os.replace(part, out); return True
    finally: part.unlink(missing_ok=True)
def facts(path):
    """Width, height and length, read from ffmpeg itself (there is no ffprobe in the small install)."""
    t = subprocess.run([ovia.ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr; m = re.search(r"Video:.*?\b(\d{2,5})x(\d{2,5})\b", t); d = ovia.seconds_of(path)
    return (int(m[1]), int(m[2]), d) if m and d else None
HEAR = "import sys,json\nfrom faster_whisper import WhisperModel\nm=WhisperModel('small.en')\nfor f in sys.argv[1:]:\n    try: t=' '.join(x.text.strip() for x in m.transcribe(f)[0])\n    except Exception: t=''\n    print(json.dumps([f,t]),flush=True)"
def fetch():
    c, r = load("candidates.json", []), load("round.json", {}); p = [i for i in dict.fromkeys(str(i) for i in load("new_picks.json", [])) if i in c][:MAX]
    if not p: stop("new_picks.json has no ids from pick_input.txt.")
    of = load("offered.json", {})
    for i in set(c) - set(p): of[i] = of.get(i, 0) + 1      # looked at twice and not picked: not offered again
    save("offered.json", of); V.mkdir(parents=True, exist_ok=True); by = {a["id"]: a for a in load("raw.json", {"ads": []})["ads"]}; book = load("ads.json", {"at": 0, "ads": []}); have = {a["id"] for a in book["ads"]}; new = []; late = 0
    for i in p:
        a, out = by[i], V / f"{i}.mp4"
        if i in have: continue
        if not out.exists():
            left = CAP - sum(f.stat().st_size for f in V.glob("*.mp4"))
            if left < 5_000_000: print("FULL: the videos take 20 GB. Tell them."); break
            if late >= 4: print("four slow videos in a row, going on with what is here"); break
            ok = False
            for u, lim in ((a["hd"], 30_000_000), (a["sd"], 60_000_000)):
                try: ok = bool(u) and get(u, out, min(lim, left))
                except (OSError, ValueError, TimeoutError) as e: print(i, "slow or failed:", type(e).__name__)
                if ok: break
            late = 0 if ok else late + 1
            if not ok: print(i, a["page"], "skipped"); continue
        f = facts(out)
        if not f: print(i, "is not a video, skipped"); out.unlink(); continue
        w, h, dur = f; ovia.ff(["-ss", min(1, dur / 3), "-i", out, "-frames:v", 1, "-vf", "scale=540:-2", V / f"{i}.jpg"]); ovia.ff(["-i", out, "-vf", f"fps={6 / min(dur, 60):.5f},scale=200:-2,tile=6x1", "-frames:v", 1, V / f"{i}_sheet.jpg"])
        new.append({**{k: a[k] for k in ("id", "page", "start", "copies", "rank", "query", "text", "title", "cta", "site")}, "w": w, "h": h, "dur": round(dur), "words": ""}); print(len(new), a["page"], flush=True)
    if new:
        q = subprocess.run([python(), "-c", HEAR, *[str(V / f"{a['id']}.mp4") for a in new]], capture_output=True, text=True, encoding="utf-8", errors="replace"); heard = {}
        for l in q.stdout.splitlines():
            try: f, t = json.loads(l); heard[Path(f).stem] = t
            except ValueError: pass
        for a in new: a["words"] = heard.get(a["id"], "")
        if not heard: print("No spoken words: the speech reader is not installed here. Go on with the pictures and the ad text.")
    save("ads.json", {"at": int(time.time()), "ads": book["ads"] + new}); so = load("sort.json", {}); todo = [a for a in book["ads"] + new if a["id"] not in so]
    (A / "sort_input.txt").write_text("\n\n".join(f"ID {a['id']} | {a['page']} | {a['copies']} copies | {a['dur']}s\nPICTURES: {V / (a['id'] + '_sheet.jpg')}\nAD TEXT: {clean(a['text'], 300)}\nSPOKEN: {a['words'][:900]}" for a in todo), encoding="utf-8")
    print(f"{len(new)} new videos, {len(todo)} to sort in {A / 'sort_input.txt'}")
def finish():
    ads, so, n, by = {a["id"] for a in load("ads.json", {"ads": []})["ads"]}, load("sort.json", {}), 0, {}
    for i, x in load("new_sort.json", {}).items():
        if i not in ads or i in so or not isinstance(x, dict): continue
        f = x.get("format") if x.get("format") in MAKE else "Other"; w = x.get("worth") if x.get("worth") in ("Yes", "Maybe", "No") else "Maybe"
        try: sc = max(0, min(100, int(x.get("score", 0))))
        except (TypeError, ValueError): sc = 0
        so[i] = {"format": f, "worth": w, "why": clean(x.get("why", ""), 300), "change": clean(x.get("change", ""), 300), "score": sc}; n += 1; by[f] = by.get(f, 0) + 1
    save("sort.json", so); q = load("queries.json", {})
    for k in load("new_queries.json", [])[:4]:
        k = clean(k, 60)
        if re.fullmatch(r"[A-Za-z0-9' ]{6,60}", k) and k not in q: q[k] = {"at": 0, "like": True}
    save("queries.json", q); [(A / f).unlink(missing_ok=True) for f in ("new_picks.json", "new_sort.json", "new_queries.json")]; r = load("round.json", {}); r["done"] = time.time(); save("round.json", r)
    print(f"{n} new ads in the app {by}" + (f", {len(ads - set(so))} NOT SORTED" if ads - set(so) else ""))
def show(i):
    a = next((x for x in feed()["ads"] if x["id"] == i), None) or stop("That ad is not in the swipe app.")
    print("\n".join(f"{k}: {a[k]}" for k in ("page", "days", "copies", "format", "dur", "site", "why", "change", "title", "text", "words"))); print("their note:", a["mark"].get("note") or "-"); print("video:", V / f"{i}.mp4"); print("pictures:", V / f"{i}_sheet.jpg"); print("link: https://www.facebook.com/ads/library/?id=" + i)
def setup():
    if not ovia.join_ready() or not ovia.venv_python().exists(): subprocess.run([sys.executable, "-m", "venv", str(ovia.HOME / ".venv")], check=True); subprocess.run([python(), "-m", "pip", "install", "-q", "pillow", "imageio-ffmpeg"], check=True)
    for what, pkg in (("phone code", "segno"), ("speech reader", "faster-whisper")):
        ok = subprocess.run([python(), "-c", f"import {pkg.replace('-', '_')}"], capture_output=True).returncode == 0 or subprocess.run([python(), "-m", "pip", "install", "-q", "--only-binary", ":all:", pkg], capture_output=True).returncode == 0
        print(f"{what}:", "ready" if ok else "could not be installed on this Python. The app works without it.")

def main(a):
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8")
        except Exception: pass
    c = (a or [""])[0]
    try:
        if c == "--serve":
            try: s = Server(("0.0.0.0", int(a[1])), H)
            except OSError: return 1
            s.serve_forever(); return 0
        if c == "start": print("swipe app:", start()); print("Same Wi-Fi as this computer. The link is private: do not post it."); return 0
        if c == "stop": print("closed" if halt() else "it was not open"); return 0
        if c == "show" and len(a) == 2: show(a[1]); return 0
        f = {"setup": setup, "queries": queries, "take": take, "fetch": fetch, "finish": finish}.get(c)
        if not f: print(__doc__); return 1
        f(); return 0
    except (ovia.Stop, OSError) as e: print("STOP:", e); return 1
    except subprocess.CalledProcessError as e: print("STOP: a setup step failed:", e); return 1

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
