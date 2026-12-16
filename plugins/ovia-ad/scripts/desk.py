#!/usr/bin/env python3
"""desk.py - what the page, the swipe app and Claude share: who you are, the buttons you pressed, a chat per batch, and your scripts. Standard library only, spends nothing.

  desk.py who [--name N] [--gid G] [--sheet S]   the person on this computer: name as in Asana, Asana id, name as in the Growth Guide
  desk.py next                     wait for a button press on the page or the phone, then print what to do (hours; costs nothing)
  desk.py presses                  every press that is not finished
  desk.py again ID                 put a press back in the line
  desk.py handed ID CHAT_ID        that batch now has its own chat
  desk.py done ID "what happened"  |  desk.py fail ID "why"
  desk.py spare add CHAT_ID | take KEY "TITLE" | drop CHAT_ID | list
  desk.py script add FILE --title T --format soap|pixar|ugc --ref AD_ID [--why W]
  desk.py script text ID FILE      a new version of that script
  desk.py script set ID [--batch N] [--naming S] [--asana URL] [--brief URL]
  desk.py script list | show ID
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

def short(title): return title[:58].strip()
def brief(r):
    """What Claude has to do for one press."""
    d, n, key, who = json.loads(r["data"]), r["id"], r["key"], me(); name = who.get("name", ""); end = [f'When it is done: desk done {n} "one line they read on the page"', f'If it cannot be done: desk fail {n} "the reason in plain words"']
    out = [f"PRESS {n}  {r['action']}  {key}", f"person: {name or 'NOT SET'}"]
    if r["action"] in ("batch", "fix"):
        chat = chats().get(key); title = d.get("title") or key
        if r["action"] == "batch":
            msg = [f"You are the chat of batch {key} only. {name} pressed Start on the Ovia Production System page.", f"Use the ovia-ad:{d['format']} skill for batch {key}, named: {title}"]
            if d.get("script"): msg.append(f"The script is the approved one: run desk.py script show {d['script']} and save its text word for word.")
            elif d.get("brief"): msg.append(f"The brief with the script: {d['brief']}")
            else: msg.append("There is no brief link. Ask for the script in this chat.")
            msg.append("Nothing is approved yet. Stop for their yes to the director's script and again for their yes to the cast, here in this chat. Spend no credits before that.")
        else: msg = [f"{name} pressed Fix on batch {key} on the page. Do step 7 of the steps: read the open notes, show the list with its cost, and wait for their yes here before any fix."]
        out += [f"chat title: {title}", f"title to start it with (under 60 letters): {short(title)}", "chat: " + (f"{chat['id']}  (send the message to this chat)" if chat else f'none yet. First: desk spare take {key} "{title}"'), "message for the chat:", "---", *msg, "---", f"Then: desk handed {n} CHAT_ID"]
    elif r["action"] == "pull": out += ["Read this person's batches from Asana, as the board skill says. Only read.", *end]
    elif r["action"] == "round": out += ["Find new ads for the swipe app: one round, as the ads skill says. The press is the person's yes to download the picked ad videos.", *end]
    elif r["action"] == "write": out += [f"Write an Ovia {d['format']} script from ad {key} in the swipe app, as the script skill says. Facts and spoken words: ads show {key}", f"Their note: {d.get('note') or '-'}", *end]
    elif r["action"] == "change": out += [f"Change script {key} the way they asked, as the script skill says. Their note: {d['note']}", *end]
    elif r["action"] == "upload":
        s = script(int(key)); out += [f"Script {key} is approved: {s['title']} ({s['format']}). Put it in the team's system by shared/team-upload.md.", f"creative strategist AND editor: {name}", f"reference ad: https://www.facebook.com/ads/library/?id={s['ref']}" if s["ref"] else "reference ad: none saved", *end]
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
    q = add("spare"); q.add_argument("what", choices=["add", "take", "drop", "list"]); q.add_argument("rest", nargs="*")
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
        elif o.cmd == "next": print(wait())
        elif o.cmd == "presses":
            with db() as c: rows = c.execute("SELECT * FROM presses WHERE state IN ('waiting','taken') ORDER BY id").fetchall()
            for r in rows: print(f"  {r['id']}  {r['action']} {r['key']}  {r['state']}  {r['at']}")
            print(f"{len(rows)} open")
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
        elif o.cmd == "script":
            x = o.rest
            if o.what == "add":
                if len(x) != 1 or not o.title or o.format not in ovia.FORMATS: raise ovia.Stop("Use: script add FILE --title T --format soap|pixar|ugc --ref AD_ID")
                t, who = Path(x[0]).expanduser().read_text(encoding="utf-8").strip(), me().get("name", "")
                if not who: raise ovia.Stop('No name yet. Run: who --name "THEIR NAME"')
                if not t: raise ovia.Stop("That file is empty.")
                if not re.fullmatch(r"\d{5,25}", o.ref or ""): raise ovia.Stop("Every script starts from one real ad. Give its Ad Library id with --ref.")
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
