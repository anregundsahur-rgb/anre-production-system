#!/usr/bin/env python3
"""ovia.py - the engine behind /ovia-ad:soap. Runs on Mac and Windows, Python 3.9+, standard library only (the join also uses Pillow + ffmpeg).

  setup                       make the work folder, the key file and the private Python for the join
  new BATCH [--name NAME]     make the batch folder
  check BATCH                 check prompts against the script; spends nothing
  approve BATCH script|cast   record the editor's yes (only after they said it)
  cast BATCH                  make the missing character sheets and places
  render BATCH [KEY ...]      make the missing takes, all at the same time, ONE generation each
  fix BATCH KEY --note "..."  one new generation of one take or cast image, after the prompt was edited
  join BATCH                  body + one file per hook, whole takes in script order
  status BATCH | credits [BATCH]

ONE GENERATION: every paid job is written to the database before it is sent and its Kie task id right after. A job is never sent twice:
if the computer sleeps, the download fails or the program is closed, the next run picks the same task up again.
"""
import argparse, base64, hashlib, json, mimetypes, os, re, shutil, sqlite3, subprocess, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path(os.environ.get("OVIA_ADS_HOME") or Path.home() / "OviaAds")
VIDEO, IMAGE = "happywan/video-prime", "nano-banana-2-1"
RATE = 47                 # Kie credits per second of 720P video, measured 2026-12-15
STILL = 20                # Kie credits per image, rough
BATCH_CAP, TOTAL_CAP = 22000, 500000   # 22,000 credits = $100
MAX_SEC, WPS_WARN, WPS_MAX = 45, 2.5, 2.9
PARALLEL = 6
API, UPLOAD = "https://api.kie.ai/api/v1", "https://kieai.redpandaai.co/api/file-base64-upload"

class Stop(Exception): pass

# ---------- database ----------
def db():
    HOME.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(HOME / "ovia.db"), timeout=60, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, batch TEXT, kind TEXT, key TEXT, ver INTEGER, state TEXT,
                 task TEXT, est INTEGER, out TEXT, err TEXT, note TEXT, at TEXT, UNIQUE(batch, kind, key, ver))""")
    c.execute("CREATE TABLE IF NOT EXISTS approvals(batch TEXT, what TEXT, hash TEXT, at TEXT, PRIMARY KEY(batch, what))")
    c.execute("CREATE TABLE IF NOT EXISTS caps(batch TEXT PRIMARY KEY, cap INTEGER)")
    return c

def now(): return time.strftime("%Y-%m-%d %H:%M:%S")

def latest(c, batch, kind, key):
    return c.execute("SELECT * FROM jobs WHERE batch=? AND kind=? AND key=? ORDER BY ver DESC LIMIT 1", (batch, kind, key)).fetchone()

def spent(c, batch=None):
    q, a = "SELECT COALESCE(SUM(est),0) FROM jobs", ()
    if batch: q, a = q + " WHERE batch=?", (batch,)
    return c.execute(q, a).fetchone()[0]

def cap_of(c, batch):
    r = c.execute("SELECT cap FROM caps WHERE batch=?", (batch,)).fetchone()
    return r[0] if r else BATCH_CAP

def reserve(batch, kind, key, ver, est, out, note=""):
    """Write the job down and take its credits out of the cap in one step, so parallel jobs cannot pass it together."""
    c = db(); c.execute("BEGIN IMMEDIATE")
    try:
        b, t, cap = spent(c, batch), spent(c), cap_of(c, batch)
        if b + est > cap: raise Stop(f"CREDIT CAP: {batch} has used about {b:,} of {cap:,} Kie credits; {key} needs about {est:,} more, so it was NOT sent.")
        if t + est > TOTAL_CAP: raise Stop(f"TOTAL CREDIT CAP: about {t:,} of {TOTAL_CAP:,} Kie credits used; {key} was NOT sent.")
        c.execute("INSERT INTO jobs(batch,kind,key,ver,state,est,out,note,at) VALUES(?,?,?,?,?,?,?,?,?)", (batch, kind, key, ver, "sending", est, out, note, now()))
        c.execute("COMMIT")
    except sqlite3.IntegrityError:
        c.execute("ROLLBACK"); raise Stop(f"{key} is already being made by another run; nothing was sent twice.")
    except BaseException:
        c.execute("ROLLBACK"); raise
    finally: c.close()

def mark(batch, kind, key, ver, **f):
    c = db(); c.execute("UPDATE jobs SET " + ",".join(k + "=?" for k in f) + " WHERE batch=? AND kind=? AND key=? AND ver=?", (*f.values(), batch, kind, key, ver)); c.close()

# ---------- Kie ----------
def api_key():
    k = os.environ.get("KIE_API_KEY", "").strip()
    f = HOME / "KIE_KEY.txt"
    if not k and f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("KIE_API_KEY="): k = line.split("=", 1)[1].strip().strip("\"'")
    if not k: raise Stop(f"No Kie key yet. Open {f} in a text editor, paste your own key after KIE_API_KEY= and save. Do not paste it in the chat.")
    return k

class Refused(Exception): pass     # Kie answered and did not accept the job: nothing was started
class Unsure(Exception): pass      # no answer: the job may or may not have started

def req(url, data=None, timeout=180):
    r = urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(), method="GET" if data is None else "POST",
                               headers={"Authorization": "Bearer " + api_key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as f: return json.loads(f.read())

def upload(path):
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    data = {"base64Data": f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode(), "uploadPath": "ovia", "fileName": Path(path).name}
    for i in range(3):
        try: return req(UPLOAD, data)["data"]["downloadUrl"]
        except Exception as e:
            if i == 2: raise Refused(f"upload of {Path(path).name} failed: {str(e)[:150]}")
            time.sleep(5 * (i + 1))

def create(model, inp):
    try:
        import kieguard              # only on Anre's Mac: his own credit guard counts these jobs too
        rid = kieguard.charge(model, inp)
    except ImportError: kieguard = rid = None
    except SystemExit as e: raise Refused(str(e))
    try: j = req(API + "/jobs/createTask", {"model": model, "input": inp})
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500:
            if rid: kieguard.refund(rid)
            raise Refused(f"Kie refused it ({e.code})")
        raise Unsure(f"Kie answered {e.code}")
    except Exception as e: raise Unsure(str(e)[:150])
    if j.get("code") != 200:
        if rid: kieguard.refund(rid)
        raise Refused(("Kie is out of credits" if j.get("code") == 402 else f"Kie refused it: {j.get('code')} {j.get('msg', '')}")[:200])
    return j["data"]["taskId"]

def poll(task, every, limit=5400):
    t0 = time.time()
    while time.time() - t0 < limit:
        try: d = req(f"{API}/jobs/recordInfo?taskId={task}")["data"]
        except Exception: time.sleep(every); continue
        if d.get("state") == "success": return json.loads(d["resultJson"])["resultUrls"][0]
        if d.get("state") == "fail": raise Refused("Kie could not make it: " + str(d.get("failMsg"))[:200])
        time.sleep(every)
    raise Unsure("still rendering; run the same command again to pick it up")

def download(url, out):
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_name(out.name + ".part")
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=600) as r, open(tmp, "wb") as f: shutil.copyfileobj(r, f)
            os.replace(tmp, out); return
        except Exception as e:
            if i == 3: raise Unsure("the download failed; run the same command again, it will not be rendered twice: " + str(e)[:120])
            time.sleep(5 * (i + 1))

# ---------- batch files ----------
def folder(batch):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", batch): raise Stop("Use only letters, numbers, - and _ in the batch name, for example B1530.")
    return HOME / batch

def load(batch):
    f = folder(batch) / "batch.json"
    if not f.exists(): raise Stop(f"No batch {batch} yet. Run: new {batch}")
    try: b = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e: raise Stop(f"batch.json is not valid: {e}")
    for k, d in (("cast", []), ("takes", []), ("body", []), ("hooks", {})): b.setdefault(k, d)
    keys = [x.get("key", "") for x in b["cast"] + b["takes"]]
    for k in keys:
        if not re.fullmatch(r"[A-Za-z0-9_]{1,40}", k): raise Stop(f"Bad key in batch.json: {k!r}. Use letters, numbers and _.")
    if len(set(keys)) != len(keys): raise Stop("Two items in batch.json share the same key.")
    return b

def ref_path(batch, r):
    """plugin:NAME.png = a product photo that ships with the plugin; anything else is inside the batch folder or a full path."""
    if r.startswith("plugin:"): return Path(__file__).resolve().parent.parent / "assets" / r[7:]
    p = Path(r).expanduser(); return p if p.is_absolute() else folder(batch) / p

def prompt_text(batch, item): return (folder(batch) / "prompts" / (item["key"] + ".txt")).read_text(encoding="utf-8").strip()

def approved(batch, what):
    c = db(); r = c.execute("SELECT hash FROM approvals WHERE batch=? AND what=?", (batch, what)).fetchone(); c.close()
    return bool(r) and r[0] == fingerprint(batch, what)

def fingerprint(batch, what):
    h = hashlib.sha256()
    if what == "script":
        for n in ("script.txt", "director_script.md"):
            f = folder(batch) / n
            if not f.exists() or not f.read_text(encoding="utf-8").strip(): raise Stop(f"{n} is empty. Write it before approving.")
            h.update(f.read_bytes())
    else:
        for it in load(batch)["cast"]:
            f = folder(batch) / "cast" / (it["key"] + ".png")
            if not f.exists(): raise Stop(f"{it['key']} is not made yet. Run cast first.")
            h.update(it["key"].encode() + f.read_bytes())
    return h.hexdigest()

# ---------- checks (free) ----------
def words(s): return re.findall(r"[a-z0-9]+", s.lower().replace("’", "").replace("'", ""))

def spoken(text):
    """Quoted text right after 'NAME (how): ' is spoken. Quotes anywhere else (a cut name, a pronunciation note) are not."""
    return [m.group(2) for m in re.finditer(r"(\([^()\"“]*\)|[A-Z][A-Z'. ]+)\s*:\s*[\"“]([^\"”]+)[\"”]", text)]

def checks(batch):
    b, bad, warn = load(batch), [], []
    if not b["takes"]: bad.append("batch.json has no takes.")
    sf = folder(batch) / "script.txt"; script = sf.read_text(encoding="utf-8") if sf.exists() else ""
    if not script.strip(): bad.append("script.txt is empty.")
    flat, said = " " + " ".join(words(script)) + " ", []
    for t in b["takes"]:
        k, sec = t["key"], t.get("seconds", 0)
        if not isinstance(sec, int) or not 2 <= sec <= MAX_SEC: bad.append(f"{k}: seconds must be a whole number from 2 to {MAX_SEC}."); continue
        try: p = prompt_text(batch, t)
        except OSError: bad.append(f"{k}: prompts/{k}.txt is missing."); continue
        refs = t.get("refs", [])
        if not refs: bad.append(f"{k}: no reference images.")
        made = {f"cast/{i['key']}.png" for i in b["cast"]}
        for r in refs:
            if r.replace("\\", "/") not in made and not ref_path(batch, r).exists(): bad.append(f"{k}: reference not found: {r}")
        top = max([int(n) for n in re.findall(r"\bImage\s?(\d+)", p)] or [0])
        if top > len(refs): bad.append(f"{k}: the prompt names Image{top} but only {len(refs)} references are listed.")
        lines = spoken(p); said += lines; n = sum(len(words(x)) for x in lines)
        if n / sec > WPS_MAX: bad.append(f"{k}: {n} spoken words in {sec} s is too many. Split the take.")
        elif n / sec > WPS_WARN: warn.append(f"{k}: {n} spoken words in {sec} s is tight.")
        for x in lines:
            if " " + " ".join(words(x)) + " " not in flat: bad.append(f"{k}: not word for word in the script: \"{x[:90]}\"")
        cuts = [float(x) for x in re.findall(r"HARD CUT at ([\d.]+)\s?s", p)]
        for m in re.finditer(r"^(?:HARD CUT at [\d.]+\s?s\s*-\s*)?[^(\n]{0,40}\(([\d.]+)-([\d.]+)s\):(.*)$", p, re.M):
            say, room = sum(len(words(x)) for x in spoken(m.group(3))), float(m.group(2)) - float(m.group(1))
            if room > 0 and say / room > 3.4: warn.append(f"{k}: {say} words in the {m.group(1)}-{m.group(2)}s shot is rushed. Give it more time.")
        if cuts != sorted(set(cuts)) or (cuts and cuts[-1] >= sec): bad.append(f"{k}: the HARD CUT times are out of order or past the end.")
        for m in re.finditer(r"\(([^()]*voice-?over[^()]*)\)\s*:", p, re.I):
            if "lips closed" not in m.group(1).lower(): bad.append(f"{k}: a voice-over line does not say 'lips closed'.")
    allsaid = " " + " ".join(words(" ".join(said))) + " "
    for m in re.finditer(r"^\W*([A-Z][A-Z'. ]+?)\s*(?:\([^)]*\))?\W{0,3}:\W{0,3}(.+)$", script, re.M):
        if m.group(1).strip() in ("TEXT", "CARD", "SUPER", "TITLE", "HOOK", "SCENE", "NOTE"): continue
        line = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", m.group(2))
        for s in re.split(r"(?<=[.!?])\s+", line):
            if words(s) and " " + " ".join(words(s)) + " " not in allsaid: warn.append(f"script line not in any take: {m.group(1).strip()}: \"{s.strip()[:80]}\"")
    keys = {t["key"] for t in b["takes"]}; used = [x for x in b["body"] if isinstance(x, str)] + [x for v in b["hooks"].values() for x in v if isinstance(x, str)]
    for x in used:
        if x not in keys: bad.append(f"body/hooks name a take that does not exist: {x}")
    for x in sorted(keys - set(used)): warn.append(f"{x} is not in the body or any hook.")
    if not b["body"]: bad.append("batch.json has no body order.")
    c = db(); cap = cap_of(c, batch)
    todo = sum(t["seconds"] * RATE for t in b["takes"] if isinstance(t.get("seconds"), int) and not latest(c, batch, "take", t["key"])) + sum(STILL for i in b["cast"] if not latest(c, batch, "cast", i["key"]))
    need = spent(c, batch) + todo; c.close()
    if todo and need > cap: bad.append(f"over budget: the whole plan needs about {need:,} Kie credits, the limit is {cap:,}. Shorten it by about {-(-(need - cap) // RATE)} seconds.")
    for x in b["body"] + [x for v in b["hooks"].values() for x in v]:
        if not isinstance(x, str) and not (isinstance(x, dict) and str(x.get("card", "")).strip()): bad.append(f"bad entry in body/hooks: {x}")
    return b, bad, warn

# ---------- paid work ----------
def make(batch, kind, item, ver, note=""):
    key = item["key"]; video = kind == "take"; ext = "mp4" if video else "png"
    where = folder(batch) / ("takes" if video else "cast")
    out = where / (f"{key}.{ext}" if not video else f"{key}_v{ver}.{ext}")
    c = db(); row = c.execute("SELECT * FROM jobs WHERE batch=? AND kind=? AND key=? AND ver=?", (batch, kind, key, ver)).fetchone(); c.close()
    try:
        if row and row["state"] == "done" and Path(row["out"]).exists(): return key, "done", "already made"
        if row and not row["task"]: return key, row["state"], row["err"] or "sent before, but Kie never confirmed it. Look in your Kie log before using fix."
        if row and row["state"] == "failed": return key, "failed", row["err"]
        if row: task = row["task"]
        else:
            text = prompt_text(batch, item)
            if video: inp = {"prompt": text, "reference_task_type": "reference", "resolution": "720P", "aspect_ratio": "9:16", "duration": item["seconds"], "audio": True}
            else: inp = {"prompt": text, "aspect_ratio": item.get("aspect", "16:9"), "resolution": "2K"}
            reserve(batch, kind, key, ver, item["seconds"] * RATE if video else STILL, str(out), note)
            try:
                urls = [upload(ref_path(batch, r)) for r in item.get("refs", [])]
                if urls: inp["reference_image_urls" if video else "image_input"] = urls
                task = create(VIDEO if video else IMAGE, inp)
            except Unsure as e:
                mark(batch, kind, key, ver, state="unsure", err=str(e)); return key, "unsure", f"{e}. Not sent again. Look in your Kie log."
            except BaseException:      # not accepted, so nothing was charged: free the credits and the one generation
                c = db(); c.execute("DELETE FROM jobs WHERE batch=? AND kind=? AND key=? AND ver=?", (batch, kind, key, ver)); c.close(); raise
            mark(batch, kind, key, ver, state="rendering", task=task)
            print(f"  sent {key}", flush=True)
        try: url = poll(task, 15 if video else 6)
        except Refused as e: mark(batch, kind, key, ver, state="failed", err=str(e)); return key, "failed", str(e)
        if not video and out.exists():
            old = where / "old"; old.mkdir(exist_ok=True); shutil.copy2(out, old / f"{key}_before_v{ver}.png")
        download(url, out); mark(batch, kind, key, ver, state="done", err=None)
        return key, "done", str(out)
    except Unsure as e: return key, "rendering", str(e)
    except (Stop, Refused) as e: return key, "not sent", str(e)
    except OSError as e: return key, "not sent", str(e)

def run(batch, kind, items):
    if not items: return []
    api_key()
    with ThreadPoolExecutor(min(PARALLEL, len(items))) as ex:
        res = list(ex.map(lambda i: make(batch, kind, i, current(batch, kind, i["key"])), items))
    for k, s, m in res: print(f"  [{s}] {k}  {m}")
    return res

def current(batch, kind, key):
    c = db(); r = latest(c, batch, kind, key); c.close(); return r["ver"] if r else 1

def money(batch):
    c = db(); s, cap, t = spent(c, batch), cap_of(c, batch), spent(c); c.close()
    print(f"credits: {batch} about {s:,} of {cap:,}   all batches about {t:,} of {TOTAL_CAP:,}")

# ---------- commands ----------
def venv_python(): return HOME / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

def c_setup(a):
    HOME.mkdir(parents=True, exist_ok=True); f = HOME / "KIE_KEY.txt"
    if not f.exists():
        f.write_text("KIE_API_KEY=\n", encoding="utf-8")
        if os.name != "nt": f.chmod(0o600)
    if not join_ready():
        print("Installing the two small tools the join needs (Pillow and ffmpeg) into", HOME / ".venv")
        if not venv_python().exists(): subprocess.run([sys.executable, "-m", "venv", str(HOME / ".venv")], check=True)
        subprocess.run([str(venv_python()), "-m", "pip", "install", "-q", "pillow", "imageio-ffmpeg"], check=True)
    print("work folder:", HOME); print("join tools: ready")
    try: api_key()
    except Stop as e: print("kie key: MISSING.", e); return 1
    try: print("kie key: works, balance", f"{float(req(API + '/chat/credit')['data']):,.0f} credits")
    except Exception as e: print("kie key: found, but Kie did not accept it or could not be reached:", str(e)[:120]); return 1

def c_new(a):
    d = folder(a.batch)
    if (d / "batch.json").exists(): raise Stop(f"{a.batch} already exists in {d}. Nothing was changed.")
    for n in ("prompts", "cast", "refs", "takes", "deliver"): (d / n).mkdir(parents=True, exist_ok=True)
    for n in ("script.txt", "director_script.md"): (d / n).touch()
    (d / "batch.json").write_text(json.dumps({"name": a.name or a.batch, "format": "soap", "cast": [], "takes": [], "body": [], "hooks": {}}, indent=2), encoding="utf-8")
    print("made", d)

def c_check(a):
    b, bad, warn = checks(a.batch)
    for x in bad: print("FIX  ", x)
    for x in warn: print("look ", x)
    sec = sum(t.get("seconds", 0) for t in b["takes"] if isinstance(t.get("seconds"), int))
    print(f"{len(b['takes'])} takes, {sec} s, about {sec * RATE + len(b['cast']) * STILL:,} Kie credits in all (cap {BATCH_CAP:,}, $100)")
    print("READY" if not bad else f"{len(bad)} to fix"); return 1 if bad else 0

def c_approve(a):
    h = fingerprint(a.batch, a.what)
    c = db(); c.execute("INSERT OR REPLACE INTO approvals VALUES(?,?,?,?)", (a.batch, a.what, h, now())); c.close(); print(a.what, "approved")

def c_cast(a):
    b = load(a.batch)
    if not approved(a.batch, "script"): raise Stop("The director's script is not approved yet, or it changed after the yes. Show it to the editor first.")
    todo, own = list(b["cast"]), {f"cast/{i['key']}.png": i["key"] for i in b["cast"]}
    done, failed = set(), False
    while todo:            # faces first, then the sheets built from them
        wave = [i for i in todo if all(own.get(r.replace("\\", "/")) is None or own[r.replace("\\", "/")] in done for r in i.get("refs", []))]
        if not wave: break
        for k, s, _ in run(a.batch, "cast", wave):
            if s == "done": done.add(k)
            else: failed = True
        todo = [i for i in todo if i not in wave]
    for i in todo: print(f"  [waiting] {i['key']}  needs an image that is not made")
    money(a.batch); return 1 if failed or todo else 0

def c_render(a):
    b, bad, _ = checks(a.batch)
    if bad: raise Stop("Not sent. Fix these first:\n  " + "\n  ".join(bad))
    for w in ("script", "cast"):
        if (w == "script" or b["cast"]) and not approved(a.batch, w): raise Stop(f"The {w} is not approved yet, or it changed after the yes. Show it to the editor first.")
    unknown = set(a.keys) - {t["key"] for t in b["takes"]}
    if unknown: raise Stop("No such take: " + ", ".join(sorted(unknown)))
    res = run(a.batch, "take", [t for t in b["takes"] if not a.keys or t["key"] in a.keys])
    money(a.batch); return 0 if all(s == "done" for _, s, _ in res) else 1

def c_fix(a):
    b = load(a.batch); kind, item = next(((k, i) for k, l in (("take", b["takes"]), ("cast", b["cast"])) for i in l if i["key"] == a.key), (None, None))
    if not item: raise Stop(f"No take or cast image called {a.key}.")
    if not a.note.strip(): raise Stop("A fix needs the editor's note.")
    c = db(); last = latest(c, a.batch, kind, a.key); c.close()
    if not last: raise Stop(f"{a.key} was never made. Use {'render' if kind == 'take' else 'cast'}.")
    if last["state"] == "rendering": raise Stop(f"{a.key} is still rendering. Run {'render' if kind == 'take' else 'cast'} again to pick it up.")
    if kind == "take":
        bad = [x for x in checks(a.batch)[1] if x.startswith(a.key + ":")]
        if bad: raise Stop("Not sent. Fix these first:\n  " + "\n  ".join(bad))
    k, s, m = make(a.batch, kind, item, last["ver"] + 1, a.note); print(f"  [{s}] {k}  {m}"); money(a.batch); return 0 if s == "done" else 1

def join_ready():
    py = venv_python()
    if py.exists() and subprocess.run([str(py), "-c", "import PIL, imageio_ffmpeg"], capture_output=True).returncode == 0: return True
    try: import PIL  # noqa: F401
    except ImportError: return False
    return bool(shutil.which("ffmpeg"))

def ffmpeg():
    f = shutil.which("ffmpeg")
    if f: return f
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()

ENC = ["-r", "24", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-video_track_timescale", "12288",
       "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart"]

def ff(args):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: raise Stop("ffmpeg: " + r.stderr.strip()[-400:])

def card(text, out):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (720, 1280), "black"); d = ImageDraw.Draw(im); size = 60
    def font(s):
        for n in ("arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
            try: return ImageFont.truetype(n, s)
            except OSError: pass
        return ImageFont.load_default(s)
    def wrap(f):
        lines, cur = [], ""
        for w in text.split():
            t = (cur + " " + w).strip()
            if cur and d.textlength(t, font=f) > 620: lines.append(cur); cur = w
            else: cur = t
        return lines + [cur]
    while size > 24 and any(d.textlength(l, font=font(size)) > 620 for l in wrap(font(size))): size -= 4
    f = font(size); lines = wrap(f); y = 640 - len(lines) * size * 0.6
    for l in lines: d.text(((720 - d.textlength(l, font=f)) / 2, y), l, font=f, fill="white"); y += size * 1.2
    png = out.with_suffix(".png"); im.save(png)
    ff(["-loop", "1", "-i", png, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "1.5", "-vf", "fps=24,format=yuv420p", *ENC, out])

def c_join(a):
    try: import PIL  # noqa: F401
    except ImportError:
        py = venv_python()
        if py.exists() and Path(sys.prefix) != HOME / ".venv": return subprocess.run([str(py), str(Path(__file__).resolve()), "join", a.batch]).returncode
        raise Stop("The join tools are missing. Run: setup")
    b = load(a.batch); d = folder(a.batch); work = d / "takes" / "ready"; work.mkdir(parents=True, exist_ok=True)
    orders = {"body": b["body"], **b["hooks"]}; c = db(); src = {}
    for name in b["hooks"]:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name): raise Stop(f"Bad hook name: {name!r}. Use letters, numbers, - and _.")
    for k in {x for o in orders.values() for x in o if isinstance(x, str)}:
        r = c.execute("SELECT * FROM jobs WHERE batch=? AND kind='take' AND key=? AND state='done' ORDER BY ver DESC LIMIT 1", (a.batch, k)).fetchone()
        if not r or not Path(r["out"]).exists(): raise Stop(f"{k} is not made yet, so nothing was joined. Run render first.")
        src[k] = Path(r["out"])
    c.close()
    for k, p in src.items():       # whole take, nothing trimmed: same size and frame rate for every file, even loudness
        out = work / (p.stem + ".mp4")
        if not out.exists() or out.stat().st_mtime < p.stat().st_mtime:
            ff(["-i", p, "-filter_complex", "[0:v]fps=24,scale=720:1280,setsar=1[v];[0:a]aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11[a]", "-map", "[v]", "-map", "[a]", *ENC, out])
        src[k] = out
    safe = re.sub(r"[^A-Za-z0-9#_-]+", "_", b.get("name") or a.batch)
    for name, order in orders.items():
        if not order: continue
        parts = []
        for x in order:
            if isinstance(x, str): parts.append(src[x]); continue
            o = work / ("card_" + hashlib.sha1(x["card"].encode()).hexdigest()[:10] + ".mp4")
            if not o.exists(): card(x["card"], o)
            parts.append(o)
        lst = work / f"{name}.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
        out = d / "deliver" / f"{safe}_{name}.mp4"; out.parent.mkdir(exist_ok=True)
        ff(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out]); print(" ", out)

def c_status(a):
    b = load(a.batch); c = db(); print(f"{a.batch}  {b.get('name', '')}\n  {folder(a.batch)}")
    for w in ("script", "cast"):
        try: ok = approved(a.batch, w)
        except Stop: ok = False
        print(f"  {w}: {'approved' if ok else 'not approved'}")
    for kind, items in (("cast", b["cast"]), ("take", b["takes"])):
        for i in items:
            r = latest(c, a.batch, kind, i["key"]); print(f"  {kind:5}{i['key']:24}{(r['state'] + '  v' + str(r['ver']) + '  ' + (r['err'] or '')) if r else 'not made'}")
    c.close()
    for f in sorted((folder(a.batch) / "deliver").glob("*.mp4")): print("  delivered", f.name)
    money(a.batch)

def c_credits(a):
    if a.raise_to is not None:
        if not a.batch or a.raise_to < 1: raise Stop("Use: credits BATCH --raise-to 70000")
        load(a.batch); c = db(); c.execute("INSERT OR REPLACE INTO caps VALUES(?,?)", (a.batch, a.raise_to)); c.close()
    c = db(); rows = [a.batch] if a.batch else [r[0] for r in c.execute("SELECT DISTINCT batch FROM jobs ORDER BY batch")]
    for x in rows: print(f"  {x:14}{spent(c, x):>9,} of {cap_of(c, x):,}")
    print(f"  {'ALL':14}{spent(c):>9,} of {TOTAL_CAP:,}"); c.close()
    try: print(f"  Kie balance   {float(req(API + '/chat/credit')['data']):,.0f}")
    except Exception: print("  Kie balance   could not be read")

def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8")
        except Exception: pass
    p = argparse.ArgumentParser(prog="ovia.py"); sub = p.add_subparsers(dest="cmd", required=True)
    def add(n, f, *args):
        q = sub.add_parser(n); q.set_defaults(f=f)
        for names, kw in args: q.add_argument(*names, **kw)
    B = (("batch",), {})
    add("setup", c_setup); add("new", c_new, B, (("--name",), {"default": ""})); add("check", c_check, B)
    add("approve", c_approve, B, (("what",), {"choices": ["script", "cast"]})); add("cast", c_cast, B)
    add("render", c_render, B, (("keys",), {"nargs": "*"})); add("fix", c_fix, B, (("key",), {}), (("--note",), {"required": True}))
    add("join", c_join, B); add("status", c_status, B); add("credits", c_credits, (("batch",), {"nargs": "?"}), (("--raise-to",), {"type": int}))
    a = p.parse_args(argv)
    try: return a.f(a) or 0
    except Stop as e: print("STOP:", e); return 1
    except subprocess.CalledProcessError as e: print("STOP: a setup step failed:", e); return 1

if __name__ == "__main__": sys.exit(main())
