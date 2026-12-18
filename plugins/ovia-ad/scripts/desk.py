#!/usr/bin/env python3
"""desk.py - what the page, the swipe app and Claude share: who you are, the buttons you pressed, a chat per batch, and your scripts. Standard library only, spends nothing.

  desk.py who [--name N] [--gid G] [--sheet S]   the person on this computer: name as in Asana, Asana id, name as in the Growth Guide
  desk.py next                     wait for a button press on the page or the phone, then print what to do (hours; costs nothing)
  desk.py presses                  every press that is not finished
  desk.py again ID                 put a press back in the line
  desk.py handed ID CHAT_ID        that batch now has its own chat
  desk.py done ID "what happened"  |  desk.py fail ID "why"
  desk.py step ID uploading|checking "text"   where a launch is, for the page
  desk.py spare add CHAT_ID | take KEY "TITLE" | drop CHAT_ID | list
  desk.py script add FILE --title T --format soap|pixar|ugc|talking|hybrid --ref AD_ID_OR_LINK_OR_FILE [--why W]
  desk.py script text ID FILE      a new version of that script
  desk.py script set ID [--batch N] [--naming S] [--asana URL] [--brief URL]
  desk.py script list | show ID
  desk.py brief KEY FILE           save the script read from a batch's brief, word for word
  desk.py asana KEY "STATUS"       copy a batch's Asana status to the page, after Asana was changed and read back
  desk.py frameio KEY LINK         the web link of that batch's own folder on Frame.io, for the page
  desk.py ideas FILE | results FILE   put found ideas, or results of launched ads, on the page (JSON)
  desk.py verdicts due | show    batches launched 7 or more days ago that have no verdict yet | the verdicts so far, with their lessons
  desk.py verdicts save --batch N --spend S --purchases P --roas R [--cpa C] [--hook-rate H] [--ctr T] [--avg A] --why "..." --lesson "..."
                                 the day-7 verdict of one launched batch; the lesson is saved with this person's own learnings
  desk.py people "A" "B" ...     names to choose from on the page, the first time
  desk.py learn add "the rule" [--batch B] | list | drop ID   what this person corrected; read it before writing or making anything
"""
import argparse, contextlib, json, os, re, sys, threading, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ovia

PORTS = range(8830, 8840)      # the page
OPEN = ("waiting", "taken")
lock = threading.Lock()

def read(n, d):
    try: return json.loads((ovia.HOME / n).read_text(encoding="utf-8"))
    except (OSError, ValueError): return d
def write(n, v):
    f = ovia.HOME / n; f.parent.mkdir(parents=True, exist_ok=True); t = f.with_name(f"{f.name}.{os.getpid()}.tmp"); t.write_text(json.dumps(v, indent=1), encoding="utf-8"); os.replace(t, f)
def set_me(**k):
    with lock:
        old = read("board.json", {})
        if "name" in k and str(old.get("name", "")).strip().lower() != k["name"].strip().lower(): old.pop("gid", None); old.pop("sheet", None)     # somebody else: never keep the last person's ids
        write("board.json", {**old, **k})
def me(): return read("board.json", {})
def good_name(n):
    n = re.sub(r"\s+", " ", str(n)).strip()[:60]
    return n if n and re.fullmatch(r"[^<>\"`$\\]+", n) else ""

@contextlib.contextmanager
def db():
    c = ovia.db()
    c.execute("CREATE TABLE IF NOT EXISTS presses(id INTEGER PRIMARY KEY, action TEXT, key TEXT, data TEXT, state TEXT, note TEXT, at TEXT, changed REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS chats(key TEXT PRIMARY KEY, id TEXT, title TEXT, at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS spares(id TEXT PRIMARY KEY, at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS scripts(id INTEGER PRIMARY KEY, title TEXT, format TEXT, ref TEXT, why TEXT, text TEXT, person TEXT, state TEXT, batch TEXT, naming TEXT, asana TEXT, brief TEXT, at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS learnings(id INTEGER PRIMARY KEY, text TEXT, batch TEXT, at TEXT)")
    try: yield c
    finally: c.close()

# ---------- button presses ----------
def press(action, key, **data):
    """Put a press in the line. The same thing pressed twice waits once."""
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        r = c.execute("SELECT id FROM presses WHERE action=? AND key=? AND state IN ('waiting','taken')", (action, key)).fetchone()
        n = r[0] if r else c.execute("INSERT INTO presses(action,key,data,state,note,at,changed) VALUES(?,?,?,'waiting','',?,?)", (action, key, json.dumps(data), ovia.now(), time.time())).lastrowid
        c.execute("COMMIT"); return n, not r
def set_press(n, state, note=""):
    with db() as c:
        if not c.execute("UPDATE presses SET state=?, note=?, changed=? WHERE id=?", (state, note[:500], time.time(), n)).rowcount: raise ovia.Stop(f"There is no press {n}.")
def take():
    with db() as c:
        c.execute("BEGIN IMMEDIATE"); r = c.execute("SELECT * FROM presses WHERE state='waiting' ORDER BY id LIMIT 1").fetchone()
        if r: c.execute("UPDATE presses SET state='taken', changed=? WHERE id=?", (time.time(), r["id"]))
        c.execute("COMMIT"); return dict(r) if r else None
def last():
    """The newest press of every kind and key, for the page."""
    with db() as c: rows = [dict(r) for r in c.execute("SELECT id,action,key,state,note,at FROM presses ORDER BY id")]
    return {f"{r['action']} {r['key']}": r for r in rows}
def chats():
    with db() as c: return {r["key"]: dict(r) for r in c.execute("SELECT * FROM chats")}
def scripts():
    with db() as c: return [dict(r) for r in c.execute("SELECT * FROM scripts ORDER BY id DESC")]
def script(n):
    with db() as c: r = c.execute("SELECT * FROM scripts WHERE id=?", (n,)).fetchone()
    if not r: raise ovia.Stop(f"There is no script {n}.")
    return dict(r)
def set_script(n, **k):
    script(n)
    with db() as c: c.execute(f"UPDATE scripts SET {','.join(x + '=?' for x in k)} WHERE id=?", (*k.values(), n))

def team_rules():
    """The rules that come with the plugin: shared/learnings.txt, "# topic", "! lock", "- learned"."""
    out, step = [], ""
    for l in (Path(__file__).resolve().parents[1] / "shared" / "learnings.txt").read_text(encoding="utf-8").splitlines():
        if l.startswith("# "): step = l[2:].strip()
        elif l[:2] in ("! ", "- ") and step: out.append({"step": step, "lock": l[0] == "!", "text": l[2:].strip()})
    return out
def learnings():
    with db() as c: return [dict(r) for r in c.execute("SELECT * FROM learnings ORDER BY id DESC")]
V_FIRST, V_AGAIN, V_RUN, V_EARLY, V_LOSE, V_WIN = 7, 14, 12, 50, 150, 300      # days after launch for the first and second read, batches a run, dollars of spend
V_WORD = {"WINNER": "Winner", "PROMISING": "Promising", "LOSER": "Loser", "TOO EARLY": "Too early"}
def verdicts(): v = read("verdicts.json", []); return v if isinstance(v, list) else []
def launched():
    """This person's launched batches, from their own Asana copy, with the days since the launch."""
    out, today = [], time.strftime("%Y-%m-%d")
    for a in read("asana.json", {}).get("ads", []):
        if a.get("asana_status") != "Launched" or not a.get("batch"): continue
        day = str(a.get("day_launched") or "")[:10]
        try: days = int((time.mktime(time.strptime(today, "%Y-%m-%d")) - time.mktime(time.strptime(day, "%Y-%m-%d"))) // 86400)
        except ValueError: days = None
        out.append({"batch": str(a["batch"]), "title": a.get("title", ""), "format": a.get("format", ""), "name": a.get("naming_scheme", ""), "launched": day, "days": days})
    return sorted(out, key=lambda r: r["launched"], reverse=True)
def verdicts_due():
    have, out = {v["batch"]: v for v in verdicts()}, []
    for r in launched():
        v = have.get(r["batch"])
        if r["days"] is None: continue
        if not v and r["days"] >= V_FIRST: out.append({**r, "why": f"day {r['days']}, no verdict yet"})
        elif v and v["verdict"] == "TOO EARLY" and not v.get("second") and r["days"] >= V_AGAIN: out.append({**r, "why": f"day {r['days']}, second and last read"})
    return out
def verdict_average():
    """The average ROAS of this person's ads in their last results check, weighted by spend. None when there is no check yet."""
    rows = [r for r in read("results.json", {}).get("rows", []) if isinstance(r.get("spend"), (int, float)) and isinstance(r.get("roas"), (int, float)) and r["spend"] > 0]
    s = sum(r["spend"] for r in rows); return round(sum(r["spend"] * r["roas"] for r in rows) / s, 2) if s else None
def verdict_of(spend, purchases, roas, avg):
    if spend < V_EARLY: return "TOO EARLY"
    if spend >= V_LOSE and (purchases == 0 or (avg and roas < 0.7 * avg)): return "LOSER"
    if spend >= V_WIN and avg and roas > avg: return "WINNER"
    return "PROMISING"
def verdict_save(o):
    b = re.sub(r"\D", "", o.batch or ""); r = next((x for x in launched() if x["batch"] == b), None)
    if not r or o.spend is None or o.purchases is None or o.roas is None: raise ovia.Stop("Use: verdicts save --batch N --spend S --purchases P --roas R --why \"...\" --lesson \"...\", for one of your launched batches.")
    avg = o.avg or verdict_average(); v = verdict_of(o.spend, o.purchases, o.roas, avg); lesson = (o.lesson or "").strip()[:300]
    if v != "TOO EARLY" and not lesson: raise ovia.Stop("Give --lesson: one line on what this result says about the script, the hook or the format.")
    old = next((x for x in verdicts() if x["batch"] == b), None)
    row = {"batch": b, "title": r["title"], "format": r["format"], "launched": r["launched"], "read_at": time.strftime("%Y-%m-%d"), "day": r["days"], "spend": round(o.spend, 2), "purchases": o.purchases, "roas": o.roas,
           "cpa": o.cpa if o.cpa is not None else (round(o.spend / o.purchases, 2) if o.purchases else None), "hook_rate": o.hook_rate, "ctr": o.ctr, "average_roas": avg, "verdict": v, "why": (o.why or "").strip()[:300], "lesson": "" if v == "TOO EARLY" else lesson}
    if old and old["verdict"] == "TOO EARLY": row["second"] = True
    write("verdicts.json", [row] + [x for x in verdicts() if x["batch"] != b])
    if row["lesson"]:
        with db() as c: c.execute("INSERT INTO learnings(text,batch,at) VALUES(?,?,?)", (f"{lesson.rstrip('.')} ({V_WORD[v].lower()}: ${o.spend:,.0f} spent, ROAS {o.roas})"[:1000], "B" + b, ovia.now()))
    return f"{b}: {V_WORD[v]} (spend ${o.spend:,.0f}, {o.purchases} purchases, ROAS {o.roas}, your average {avg if avg else 'unknown'})"
def files(key, kind):
    d = ovia.HOME / "uploads" / key / kind; return sorted((p for p in d.glob("*") if p.is_file() and not p.name.startswith(".") and p.suffix != ".part"), key=lambda p: [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", p.name)]) if d.is_dir() else []
FOLDER = re.compile(r"https://next\.frame\.io/project/[0-9a-f-]{36}/[0-9a-f-]{36}")
def folder_link(key, u=None):
    """The batch's own folder on Frame.io. With a link: keep it."""
    all_ = read("frameio.json", {})
    if u is None: return all_.get(key, "")
    u = str(u).strip().split("?")[0].split("#")[0].rstrip("/")
    if not FOLDER.fullmatch(u): raise ovia.Stop("Open the batch's folder on Frame.io and copy the link from the address bar.")
    write("frameio.json", {**all_, key: u}); return u
STATUSES = ("Writing Copy", "Ready To Be Edited", "In Progress", "Pending Review", "In Revisions", "Ready For Launch", "Launched")
def asana_status(key, status):
    """The page's copy of one batch's status, after Asana itself was changed and read back."""
    if status not in STATUSES: raise ovia.Stop("Use one of: " + ", ".join(STATUSES))
    d = read("asana.json", {}); r = next((r for r in d.get("ads", []) if key == "B" + str(r["batch"])), None)
    if not r: raise ovia.Stop("That batch is not on the page.")
    r["asana_status"] = status; write("asana.json", d)
def brief_script(key):
    f = ovia.HOME / "briefs" / f"{key}.txt"; return f.read_text(encoding="utf-8") if f.is_file() else ""
TEXT = lambda x, n: " ".join(str(x if x is not None else "").split())[:n]
WEB = lambda u: str(u)[:500] if str(u).startswith("https://") else ""
def save_found(kind, f):
    """Ideas or results from a JSON file, cleaned: only the known fields, only https links."""
    try: d = json.loads(Path(f).expanduser().read_text(encoding="utf-8"))
    except ValueError: raise ovia.Stop("That file is not JSON.")
    rows = d.get("rows" if kind == "results" else "ideas") if isinstance(d, dict) else d
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows): raise ovia.Stop("Give a JSON list with one entry for each.")
    num = lambda x: x if isinstance(x, (int, float)) and not isinstance(x, bool) else None; base = {"at": time.strftime("%Y-%m-%d %H:%M"), "note": TEXT(d.get("note", ""), 600) if isinstance(d, dict) else ""}
    if kind == "results": write("results.json", {**base, "rows": [{**{k: TEXT(r.get(k), 300) for k in ("batch", "title", "strategist", "editor", "verdict", "lesson")}, **{k: num(r.get(k)) for k in ("spend", "purchases", "roas", "days")}} for r in rows[:300]]})
    else:
        old = read("ideas.json", []); n = max([i["id"] for x in old for i in x["ideas"]] + [0]); good = [{"id": n + k + 1, "format": r.get("format") if r.get("format") in ovia.FORMATS else "soap", "url": WEB(r.get("url")), **{x: TEXT(r.get(x), 600) for x in ("title", "avatar", "why", "proof")}} for k, r in enumerate(rows[:8])]
        if not all(i["url"] for i in good): raise ovia.Stop("Every idea needs the https link of the real ad it is based on.")
        write("ideas.json", [{**base, "angle": TEXT(d.get("angle", ""), 200) if isinstance(d, dict) else "", "ideas": good}, *old][:12])
    return len(rows)

def short(title): return title[:58].strip()
def brief(r):
    """What Claude has to do for one press."""
    d, n, key, who = json.loads(r["data"]), r["id"], r["key"], me(); name = who.get("name", ""); end = [f'When it is done: desk done {n} "one line they read on the page"', f'If it cannot be done: desk fail {n} "the reason in plain words"']
    out = [f"PRESS {n}  {r['action']}  {key}", f"person: {name or 'NOT SET'}"]
    if r["action"] in ("batch", "fix", "bonus"):
        chat = chats().get(key); title = d.get("title") or key
        if r["action"] == "batch":
            msg = [f"You are the chat of batch {key} only. {name} pressed Start on the Ovia Production System page.", f"Use the ovia-ad:{d['format']} skill for batch {key}, named: {title}"]
            if d.get("script"): msg.append(f"The script is the approved one: run desk.py script show {d['script']} and save its text word for word.")
            elif d.get("brief"): msg.append(f"The brief with the script: {d['brief']}")
            else: msg.append("There is no brief link. Ask for the script in this chat.")
            if brief_script(key): msg.append(f"The strategist's script was already read from the brief, word for word: {ovia.HOME / 'briefs' / (key + '.txt')}")
            if files(key, "person"): msg.append("Their own pictures of people or places (use each as that reference, make no replacement): " + ", ".join(map(str, files(key, "person"))))
            msg.append("Nothing is approved yet. Stop for their yes to the director's script and again for their yes to the cast, here in this chat. Spend no credits before that.")
        elif r["action"] == "bonus": msg = [f"{name} asked for ONE bonus clip for batch {key}, near {d.get('near') or 'the body'}: {d['note']}", "Do step 8 of the steps: write its prompt, show its cost, and wait for their yes here."] + (["Pictures with it: " + ", ".join(str(ovia.HOME / "uploads" / key / "note" / x) for x in d["images"])] if d.get("images") else [])
        else: msg = [f"{name} pressed Fix on batch {key} on the page. Do step 7 of the steps: read the open notes, show the list with its cost, and wait for their yes here before any fix."]
        out += [f"chat title: {title}", f"title to start it with (under 60 letters): {short(title)}", "chat: " + (f"{chat['id']}  (send the message to this chat)" if chat else f'none yet. First: desk spare take {key} "{title}"'), "message for the chat:", "---", *msg, "---", f"Then: desk handed {n} CHAT_ID"]
    elif r["action"] == "pull": out += ["Read this person's batches from Asana, as the board skill says. Only read.", *end]
    elif r["action"] == "round": out += ["Find new ads for the swipe app: one round, as the ads skill says. The press is the person's yes to download the picked ad videos.", *end]
    elif r["action"] == "write":
        src = f"ad {key} in the swipe app. Facts and spoken words: ads show {key}" if key.isdigit() else f"the video they uploaded: {ovia.HOME / 'uploads' / 'NEW' / 'ref' / d['file']}" if d.get("file") else f"this ad: {d['url']}" if d.get("url") else "the ad in the swipe app that fits their idea best (saved ones first). The idea is the twist, never a script from nothing"
        out += [f"Write an Ovia {d['format']} script, as the script skill says. Start from {src}", f"Their idea or note: {d.get('note') or '-'}", *end]
    elif r["action"] == "ideas": out += ["Find up to 5 ideas worth making, as the script skill says under Find ideas. Nothing is written yet.", f"Angle they typed: {d.get('note') or 'none: start from what is winning'}", *end]
    elif r["action"] == "results": out += ["Read how their launched ads are doing, as the results skill says. Only read.", *end]
    elif r["action"] == "verdicts": out += ["Give each batch that is due its day-7 verdict, as the results skill says under Day-7 verdicts. Only read in Ads Manager.", *end]
    elif r["action"] == "brief": out += [f"Read the script of batch {key} from its brief: {d['url']}", f"Use the Google Docs or Drive connector, read only: no edits, no comments. Write the script part (hooks, body, CTA and the strategist's notes), every word as written, to a file, then: desk brief {key} FILE", *end]
    elif r["action"] == "launch": out += [f"READY TO LAUNCH for batch {key} only, by shared/launch.md. Their press and its question are the go-ahead for this one batch.", f"Folder on this computer: {d['folder']}  ({d['count']} videos)", f"Asana task: {d['asana']}", *end]
    elif r["action"] == "change": out += [f"Change script {key} the way they asked, as the script skill says. Their note: {d['note']}", *end]
    elif r["action"] == "upload":
        s = script(int(key)); out += [f"Script {key} is approved: {s['title']} ({s['format']}). Put it in the team's system by shared/team-upload.md.", f"creative strategist AND editor: {name}", "reference ad: " + (f"https://www.facebook.com/ads/library/?id={s['ref']}" if s["ref"].isdigit() else s["ref"]), *end]
    return "\n".join(out)

# ---------- the page, if it is open ----------
def ask(port, path="/api/ping", data=None):
    q = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, headers={"X-Ovia": "1"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=2) as f: return json.loads(f.read())
    except Exception: return None
def page():
    for p in PORTS:
        r = ask(p)
        if isinstance(r, dict) and "ovia-board" in r: return p
def wait(hours=12):
    end, port, look = time.time() + hours * 3600, None, 0
    while time.time() < end:
        write("listening.json", {"at": time.time()}); r = take()
        if r: return brief(r)
        if time.time() > look:      # keeps the page open while Claude listens
            port = port if port and ask(port, "/api/wait") else page(); look = time.time() + 30
        time.sleep(1.5)
    return "NOTHING PRESSED. Run next again."
def listening():
    if time.time() - read("listening.json", {}).get("at", 0) < 12: return "yes"
    with db() as c: return "busy" if c.execute("SELECT 1 FROM presses WHERE state='taken' AND changed>?", (time.time() - 900,)).fetchone() else "no"

def main(a):
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8")
        except Exception: pass
    p = argparse.ArgumentParser(prog="desk.py"); sub = p.add_subparsers(dest="cmd", required=True); add = sub.add_parser
    q = add("who"); [q.add_argument("--" + x) for x in ("name", "gid", "sheet")]
    add("next"); add("presses"); add("again").add_argument("id", type=int)
    q = add("handed"); q.add_argument("id", type=int); q.add_argument("chat")
    for x in ("done", "fail"): q = add(x); q.add_argument("id", type=int); q.add_argument("text")
    q = add("step"); q.add_argument("id", type=int); q.add_argument("name", choices=["uploading", "checking"]); q.add_argument("text")
    q = add("spare"); q.add_argument("what", choices=["add", "take", "drop", "list"]); q.add_argument("rest", nargs="*")
    q = add("brief"); q.add_argument("key"); q.add_argument("file")
    q = add("frameio"); q.add_argument("key"); q.add_argument("link")
    q = add("asana"); q.add_argument("key"); q.add_argument("status")
    for x in ("ideas", "results"): add(x).add_argument("file")
    q = add("verdicts"); q.add_argument("what", choices=["due", "show", "save"]); q.add_argument("--batch"); q.add_argument("--purchases", type=int); q.add_argument("--why"); q.add_argument("--lesson")
    for x in ("spend", "roas", "cpa", "hook-rate", "ctr", "avg"): q.add_argument("--" + x, type=float)
    add("people").add_argument("names", nargs="+")
    q = add("learn"); q.add_argument("what", choices=["add", "list", "drop"]); q.add_argument("text", nargs="?", default=""); q.add_argument("--batch", default="")
    q = add("script"); q.add_argument("what", choices=["add", "text", "set", "list", "show"]); q.add_argument("rest", nargs="*"); [q.add_argument("--" + x, default=None) for x in ("title", "format", "ref", "why", "batch", "naming", "asana", "brief")]
    o = p.parse_args(a)
    try:
        if o.cmd == "who":
            k = {x: good_name(getattr(o, x)) for x in ("name", "sheet") if getattr(o, x) is not None}
            if "" in k.values(): raise ovia.Stop("Use only a name.")
            if o.gid is not None:
                if not o.gid.isdigit(): raise ovia.Stop("--gid is the person's Asana id, only digits.")
                k["gid"] = o.gid
            if "name" in k: set_me(name=k.pop("name"))
            if k: set_me(**k)
            w = me(); print("name:", w.get("name") or "not set"); print("asana id:", w.get("gid") or "not checked yet"); print("growth guide name:", w.get("sheet") or "not checked yet")
        elif o.cmd == "people":
            n = [good_name(x) for x in o.names][:80]
            if "" in n: raise ovia.Stop("Use only names.")
            write("people.json", list(dict.fromkeys(n))); print(len(n), "names on the page to choose from")
        elif o.cmd == "next": print(wait())
        elif o.cmd == "presses":
            with db() as c: rows = c.execute("SELECT * FROM presses WHERE state IN ('waiting','taken') ORDER BY id").fetchall()
            for r in rows: print(f"  {r['id']}  {r['action']} {r['key']}  {r['state']}  {r['at']}")
            print(f"{len(rows)} open")
        elif o.cmd == "step": set_press(o.id, "taken", o.name + "|" + o.text); print("saved")
        elif o.cmd == "asana": asana_status(o.key, o.status); print("saved")
        elif o.cmd == "frameio": folder_link(o.key, o.link); print("saved")
        elif o.cmd == "again": set_press(o.id, "waiting"); print("back in the line")
        elif o.cmd in ("done", "fail"): set_press(o.id, "done" if o.cmd == "done" else "failed", o.text); print("saved")
        elif o.cmd == "handed":
            with db() as c:
                r = c.execute("SELECT * FROM presses WHERE id=?", (o.id,)).fetchone()
                if not r: raise ovia.Stop(f"There is no press {o.id}.")
                t = json.loads(r["data"]).get("title") or (chats().get(r["key"]) or {}).get("title") or r["key"]; c.execute("INSERT OR REPLACE INTO chats VALUES(?,?,?,?)", (r["key"], o.chat, t, ovia.now()))
            set_press(o.id, "done", "Claude has it in its own chat"); print("saved:", r["key"], "->", o.chat)
        elif o.cmd == "spare":
            x = o.rest
            with db() as c:
                if o.what in ("add", "drop"):
                    if len(x) != 1: raise ovia.Stop(f"Use: spare {o.what} CHAT_ID")
                    c.execute("INSERT OR IGNORE INTO spares VALUES(?,?)" if o.what == "add" else "DELETE FROM spares WHERE id=?", (x[0], ovia.now()) if o.what == "add" else (x[0],))
                if o.what == "take":
                    if len(x) != 2: raise ovia.Stop('Use: spare take KEY "TITLE"')
                    c.execute("BEGIN IMMEDIATE"); r = c.execute("SELECT id FROM spares ORDER BY at, rowid LIMIT 1").fetchone()
                    if r: c.execute("DELETE FROM spares WHERE id=?", (r[0],)); c.execute("INSERT OR REPLACE INTO chats VALUES(?,?,?,?)", (x[0], r[0], x[1], ovia.now()))
                    c.execute("COMMIT"); print(r[0] if r else "NONE")
                print(f"{c.execute('SELECT COUNT(*) FROM spares').fetchone()[0]} spare chats")
        elif o.cmd == "brief":
            t = Path(o.file).expanduser().read_text(encoding="utf-8").strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", o.key) or not t: raise ovia.Stop("Use: brief KEY FILE, with a file that has the script in it.")
            f = ovia.HOME / "briefs" / f"{o.key}.txt"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t, encoding="utf-8"); print("saved, it is on the batch's Script page")
        elif o.cmd in ("ideas", "results"): print(f"{save_found(o.cmd, o.file)} on the page")
        elif o.cmd == "verdicts":
            if o.what == "save": print(verdict_save(o))
            elif o.what == "show": print("\n".join(f"B{v['batch']}  {V_WORD[v['verdict']]}  {v['read_at']}  spend ${v['spend']:,.0f}  ROAS {v['roas']}  |  {v['lesson'] or v['why']}" for v in verdicts()[:12]) or "No verdicts yet.")
            else:
                d = verdicts_due(); avg = verdict_average(); print(f"Your average ROAS: {avg}" if avg else "No average yet: check results first, or pass --avg.")
                print("\n".join(f"{r['batch']} | {r['title']} | {r['format']} | launched {r['launched']} | ad set name starts: {r['name'] or 'BATCH#' + r['batch']} | {r['why']}" for r in d[:V_RUN]) or "Nothing is due today.")
                if len(d) > V_RUN: print(f"({len(d) - V_RUN} more are due; they come on the next runs)")
        elif o.cmd == "learn":
            if o.what == "add":
                if not o.text.strip(): raise ovia.Stop("Write the rule.")
                with db() as c: c.execute("INSERT INTO learnings(text,batch,at) VALUES(?,?,?)", (o.text.strip()[:1000], o.batch[:40], ovia.now()))
                print("saved")
            elif o.what == "drop":
                with db() as c: c.execute("DELETE FROM learnings WHERE id=?", (o.text,))
                print("removed")
            else:
                print("THIS PERSON'S OWN RULES"); [print(f"  {l['id']}  {l['text']}" + (f"  (from {l['batch']})" if l["batch"] else "")) for l in learnings()] or print("  none yet")
                step = None; print("\nTEAM RULES (! = lock)")
                for l in team_rules():
                    if l["step"] != step: step = l["step"]; print(step)
                    print(" ", "!" if l["lock"] else "-", l["text"])
        elif o.cmd == "script":
            x = o.rest
            if o.what == "add":
                if len(x) != 1 or not o.title or o.format not in ovia.FORMATS: raise ovia.Stop("Use: script add FILE --title T --format soap|pixar|ugc|talking|hybrid --ref AD")
                t, who = Path(x[0]).expanduser().read_text(encoding="utf-8").strip(), me().get("name", "")
                if not who: raise ovia.Stop('No name yet. Run: who --name "THEIR NAME"')
                if not t: raise ovia.Stop("That file is empty.")
                if not re.fullmatch(r"\d{5,25}|https://\S{4,500}|[\w .#-]{1,120}\.(mp4|mov|webm|m4v)", o.ref or ""): raise ovia.Stop("Every script starts from one real ad. Give its Ad Library id, its link or the uploaded file's name with --ref.")
                with db() as c: n = c.execute("INSERT INTO scripts(title,format,ref,why,text,person,state,batch,naming,asana,brief,at) VALUES(?,?,?,?,?,?,'review','','','','',?)", (o.title.strip()[:120], o.format, o.ref, o.why or "", t, who, ovia.now())).lastrowid
                print(f"script {n} is on the page, under Scripts to review")
            elif o.what == "list": [print(f"  {s['id']}  {s['state']:9} {('B' + s['batch']) if s['batch'] else '-':7} {s['format']:6} {s['title']}") for s in scripts()]
            elif not x or not x[0].isdigit(): raise ovia.Stop(f"Use: script {o.what} ID")
            elif o.what == "show": s = script(int(x[0])); print("\n".join(f"{k}: {s[k]}" for k in ("title", "format", "person", "state", "batch", "naming", "ref", "why")) + "\n---\n" + s["text"])
            elif o.what == "text":
                if len(x) != 2: raise ovia.Stop("Use: script text ID FILE")
                if script(int(x[0]))["state"] != "review": raise ovia.Stop("That script is already approved. Its words do not change any more.")
                t = Path(x[1]).expanduser().read_text(encoding="utf-8").strip()
                if not t: raise ovia.Stop("That file is empty.")
                set_script(int(x[0]), text=t); print("saved")
            else:
                s, k = script(int(x[0])), {y: getattr(o, y).strip() for y in ("batch", "naming", "asana", "brief") if getattr(o, y)}
                if s["state"] == "review": raise ovia.Stop("They have not approved that script yet.")
                if "batch" in k and not k["batch"].isdigit(): raise ovia.Stop("--batch is only the number.")
                if any(not k[y].startswith("https://") for y in ("asana", "brief") if y in k): raise ovia.Stop("Give links that start with https://")
                if k: set_script(int(x[0]), **k)
                if script(int(x[0]))["batch"]: set_script(int(x[0]), state="uploaded")
                print("saved")
        return 0
    except (ovia.Stop, OSError) as e: print("STOP:", e); return 1

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
