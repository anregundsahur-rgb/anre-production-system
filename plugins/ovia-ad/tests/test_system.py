"""Free test of the page's buttons, the chats, the scripts and the swipe app, as a new team member. No network, no credits.  python3 tests/test_system.py"""
import http.client, io, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest
from contextlib import redirect_stdout
from pathlib import Path
TMP = Path(tempfile.mkdtemp(prefix="ovia new person ")); os.environ["OVIA_ADS_HOME"] = str(TMP / "OviaAds")
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "scripts"))
import ads, board, desk, ovia

def cli(m, *a):
    f = io.StringIO()
    with redirect_stdout(f): c = m.main([str(x) for x in a])
    return c, f.getvalue()
COOKIE = [""]
def call(port, m, path, body=None, **h):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10); h = {"Host": f"localhost:{port}", **({"Cookie": COOKIE[0]} if COOKIE[0] and "Cookie" not in h else {}), **{k.replace("_", "-"): v for k, v in h.items()}}
    c.request(m, path, json.dumps(body) if body is not None else None, h); r = c.getresponse(); t = r.read(); c.close(); return r.status, t, dict(r.getheaders())
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.s = board.Server(("127.0.0.1", 0), board.H); c.a = ads.Server(("127.0.0.1", 0), ads.H); c.p, c.q = c.s.server_port, c.a.server_port
        for x in (c.s, c.a): threading.Thread(target=x.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(c): [(x.shutdown(), x.server_close()) for x in (c.s, c.a)]
    def go(s, path, body, code=200): r = call(s.p, "POST", path, body, X_Ovia="1"); s.assertEqual(r[0], code, r[1]); return json.loads(r[1])
    def up(s, path, body, code):
        c = http.client.HTTPConnection("127.0.0.1", s.p, timeout=10); c.request("POST", path, body, {"Host": f"localhost:{s.p}", "X-Ovia": "1", "Cookie": COOKIE[0]}); r = c.getresponse(); t = r.read(); c.close(); s.assertEqual(r.status, code, t); return json.loads(t)
    def home(s): return json.loads(call(s.p, "GET", "/api/home")[1])
    def next(s):
        r = desk.take(); s.assertIsNotNone(r); return r["id"], desk.brief(r)
    def test_1_name_first(s):
        s.assertEqual(s.home()["name"], ""); s.go("/api/start", {"what": "pull"}, 401); s.go("/api/name", {"name": "<b>"}, 400); s.go("/api/unlock", {"code": "4821", "again": "4821"}, 400); s.go("/api/name", {"name": "Edwin  Test"})
        # the passcode: chosen once, then nothing opens without it
        s.assertEqual(s.home()["locked"], "set"); s.go("/api/unlock", {"code": "12", "again": "12"}, 400); s.go("/api/unlock", {"code": "4821", "again": "4822"}, 400); s.go("/api/start", {"what": "pull"}, 401)
        r = call(s.p, "POST", "/api/unlock", {"code": "4821", "again": "4821"}, X_Ovia="1"); s.assertEqual(r[0], 200); ck = r[2]["Set-Cookie"]; s.assertIn("HttpOnly", ck); s.assertIn("SameSite=Strict", ck); s.assertNotIn("4821", json.loads((ovia.HOME / "passcode.json").read_text()).values())
        h = s.home(); s.assertEqual(sorted(h), ["locked", "name", "people"]); s.assertEqual(h["locked"], "ask"); s.go("/api/name", {"name": "Thief"}, 401); s.go("/api/unlock", {"code": "9999", "again": "9999"}, 400)
        for p in ("/api/batch/B1", "/up/B1/final/a.mp4", "/file/B1/takes/a.mp4", "/api/phone.svg"): s.assertEqual(call(s.p, "GET", p)[0], 401)
        for _ in range(4): s.go("/api/unlock", {"code": "0000"}, 400)
        s.assertIn("Wait", s.go("/api/unlock", {"code": "4821"}, 400)["error"]); board.wrong["until"] = 0; COOKIE[0] = ck.split(";")[0]; s.assertNotIn("locked", s.home()); s.go("/api/lock", {}); s.assertEqual(s.home()["locked"], "ask"); COOKIE[0] = call(s.p, "POST", "/api/unlock", {"code": "4821"}, X_Ovia="1")[2]["Set-Cookie"].split(";")[0]
        s.assertIn("Edwin Test", cli(desk, "who")[1]); n, t = s.next(); s.assertIn("pull", t); cli(desk, "done", n, "Read 2 batches")
        cli(desk, "who", "--gid", "123", "--sheet", "Edwin"); s.assertEqual(desk.me()["gid"], "123")
        cli(desk, "who", "--name", "Edwin Test"); s.assertEqual(desk.me()["gid"], "123"); cli(desk, "who", "--name", "Dexter Test"); s.assertNotIn("gid", desk.me()); s.assertNotIn("sheet", desk.me()); cli(desk, "who", "--name", "Edwin Test")
    def test_2_start_gives_a_chat(s):
        scheme = "BATCH#1700-Edwin_Edwin_" + "AVeryLongTitleThatGoesOnAndOn" * 2 + "_IMIT"; f = lambda n, v: {"gid": "9", "name": n, "display_value": v}
        raw = TMP / "a.json"; raw.write_text(json.dumps({"data": [{"gid": "1", "name": "BATCH#1700 - The Cake", "custom_fields": [f("Status", "Ready To Be Edited"), f("BRIEF LINK", "https://docs.google.com/x"), f("NAMING SCHEME", scheme), f("FORMAT", "AI Soap")]}]})); s.assertEqual(cli(board, "asana", raw)[0], 0)
        s.go("/api/start", {"what": "batch", "key": "B1700", "format": "film"}, 400); s.go("/api/start", {"what": "batch", "key": "B9", "format": "soap"}, 400)
        s.assertTrue(s.go("/api/start", {"what": "batch", "key": "B1700", "format": "soap"})["new"]); s.assertFalse(s.go("/api/start", {"what": "batch", "key": "B1700", "format": "soap"})["new"])
        n, t = s.next(); s.assertIsNone(desk.take()); s.assertIn("chat title: " + scheme, t); s.assertIn("https://docs.google.com/x", t); s.assertIn("ovia-ad:soap", t); s.assertIn("spare take B1700", t)
        s.assertLess(len(desk.short(scheme)), 60); s.assertIn("NONE", cli(desk, "spare", "take", "B1700", scheme)[1]); cli(desk, "spare", "add", "local_1"); cli(desk, "spare", "add", "local_2"); s.assertIn("local_1", cli(desk, "spare", "take", "B1700", scheme)[1]); s.assertIn("1 spare", cli(desk, "spare", "list")[1])
        cli(desk, "handed", n, "local_1"); h = s.home(); s.assertEqual(h["chats"]["B1700"]["title"], scheme); s.assertEqual(h["presses"]["batch B1700"]["state"], "done")
        s.go("/api/start", {"what": "fix", "key": "B1700"}, 400); cli(ovia, "new", "B1700"); s.go("/api/note", {"batch": "B1700", "key": "ALL", "text": "louder"}); s.go("/api/start", {"what": "fix", "key": "B1700"}); n, t = s.next(); s.assertIn("local_1  (send", t); s.assertIn("wait for their yes", t); cli(desk, "handed", n, "local_1")
    def test_3_script_to_asana(s):
        f = TMP / "s.txt"; f.write_text("HOOK 1\nANNA: You ate my cake."); s.assertEqual(cli(desk, "script", "add", f, "--title", "Cake", "--format", "soap")[0], 1)
        s.assertEqual(cli(desk, "script", "add", f, "--title", "Cake", "--format", "soap", "--ref", "1234567890")[0], 0); x = s.home()["scripts"][0]; k = str(x["id"]); s.assertEqual((x["state"], x["person"]), ("review", "Edwin Test"))
        s.assertEqual(cli(desk, "script", "set", k, "--batch", "1701")[0], 1); s.go("/api/start", {"what": "make", "key": k}, 400); s.go("/api/start", {"what": "change", "key": k, "note": ""}, 400)
        s.go("/api/start", {"what": "change", "key": k, "note": "funnier"}); n, t = s.next(); s.assertIn("funnier", t); f.write_text("HOOK 1\nANNA: You ate my whole cake."); cli(desk, "script", "text", k, f); cli(desk, "done", n, "Changed")
        s.go("/api/name", {"name": "Dexter Test"}); cli(desk, "done", s.next()[0], "x"); s.go("/api/start", {"what": "approve", "key": k}, 400); cli(desk, "who", "--name", "Edwin Test")
        s.go("/api/start", {"what": "approve", "key": k}); n, t = s.next(); s.assertIn("creative strategist AND editor: Edwin Test", t); s.assertEqual(cli(desk, "script", "text", k, f)[0], 1); s.go("/api/start", {"what": "approve", "key": k}, 400)
        s.assertEqual(cli(desk, "script", "set", k, "--asana", "javascript:1")[0], 1); cli(desk, "script", "set", k, "--batch", "1701", "--naming", "BATCH#1701-Edwin_Edwin_Cake_IMIT"); cli(desk, "fail", n, "No task yet"); s.assertEqual(s.home()["scripts"][0]["state"], "uploaded")
        s.go("/api/start", {"what": "upload", "key": k}); n, _ = s.next(); cli(desk, "script", "set", k, "--asana", "https://app.asana.com/1", "--brief", "https://docs.google.com/2"); cli(desk, "done", n, "It is B1701"); s.go("/api/start", {"what": "upload", "key": k}, 400)
        s.go("/api/start", {"what": "make", "key": k}); n, t = s.next(); s.assertIn("B1701", t); s.assertIn("script show " + k, t); s.assertIn("whole cake", cli(desk, "script", "show", k)[1]); cli(desk, "again", n); s.assertEqual(s.next()[0], n); cli(desk, "handed", n, "local_9")
    def test_4_swipe_app(s):
        s.assertTrue(ads.key()); i = "123456789012345"; (ads.V / f"{i}.mp4").write_bytes(b"v" * 100); ads.save("ads.json", {"at": 1, "ads": [{"id": i, "page": "Brand", "copies": 4, "start": 1, "text": "t", "title": "", "cta": "", "site": "", "words": "hello", "w": 9, "h": 16, "dur": 30}]}); C = {"Cookie": "k=" + ads.key()}
        s.assertEqual(call(s.q, "GET", "/api/feed")[0], 403); s.assertEqual(call(s.q, "GET", "/?k=wrong")[0], 403); r = call(s.q, "GET", "/?k=" + ads.key()); s.assertEqual(r[0], 200); s.assertIn("HttpOnly", r[2]["Set-Cookie"])
        j = json.loads(call(s.q, "GET", "/api/feed", **C)[1]); s.assertEqual((j["who"], len(j["ads"])), ("Edwin Test", 1)); s.assertEqual(call(s.q, "GET", f"/v/{i}.mp4", Range="bytes=0-9", **C)[0], 206)
        for p in ("/key.txt", "/v/../key.txt", "/v/%2e%2e/key.txt", "/file/board.json", "/marks.json"): s.assertEqual(call(s.q, "GET", p, **C)[0], 404)
        O = {**C, "Content_Type": "application/json", "Origin": f"http://localhost:{s.q}"}; b = {"id": i, "format": "Soap opera", "note": "her face"}
        s.assertEqual(call(s.q, "POST", "/api/make", b, **{**O, "Origin": "http://evil.com"})[0], 403); s.assertEqual(call(s.q, "POST", "/api/stop", {}, **O)[0], 404); s.assertEqual(call(s.q, "POST", "/api/make", b, **O)[0], 200); s.assertEqual(call(s.q, "POST", "/api/make", b, **O)[0], 409)
        n, t = s.next(); s.assertIn("her face", t); s.assertIn("Write an Ovia soap script", t); s.assertIn("ad " + i, t); cli(desk, "done", n, "ok"); s.assertIn("hello", cli(ads, "show", i)[1]); s.assertEqual(call(s.q, "POST", "/api/mark", {"id": i, "what": "liked", "on": True}, **O)[0], 200); s.assertEqual(call(s.q, "POST", "/api/round", {}, **O)[0], 200); n, t = s.next(); s.assertIn("one round", t); cli(desk, "done", n, "ok")
    def test_5_a_round(s):
        if not shutil.which("ffmpeg"): s.skipTest("no ffmpeg")
        home = TMP / "person"; (home / "Downloads").mkdir(parents=True); keep = ads.Path.home; ads.Path.home = classmethod(lambda c: home); real, hear = ads.get, ads.HEAR
        try:
            s.assertEqual(cli(ads, "queries")[0], 0); js = (ads.A / "collect_now.js").read_text(encoding="utf-8"); s.assertNotIn("__QUERIES__", js); s.assertIn("page:|Brand", js); s.assertEqual(cli(ads, "take")[0], 1); time.sleep(0.05)
            base = {"start": 1, "copies": 5, "rank": 1, "query": "q", "title": "", "cta": "Shop now", "site": "x.com", "sd": "https://a.fbcdn.net/1", "hd": ""}; L = [{**base, "id": "2234567890", "page": "Good", "text": "a story"}, {**base, "id": "3234567890", "page": "Ovia", "text": "ours", "site": "oviaessentials.com"}, {**base, "id": "4234567890", "page": "New", "text": "x", "start": int(time.time()), "copies": 1}, {**base, "id": "../evil", "page": "Bad", "text": "y"}]
            (home / "Downloads" / "topads_raw.json").write_text(json.dumps({"at": 1, "ads": L})); c, t = cli(ads, "take"); s.assertIn("1 new and proven", t)
            s.assertFalse(real("https://evil.com/a.mp4", TMP / "x.mp4", 9)); ads.HEAR = "import sys,json\nfor f in sys.argv[1:]: print(json.dumps([f,'she said it']))"
            def fake(u, out, lim): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=360x640:r=10:d=3", "-pix_fmt", "yuv420p", str(out)], check=True); return True
            ads.get = fake; ads.save("new_picks.json", ["2234567890", "999"]); c, t = cli(ads, "fetch"); s.assertEqual(c, 0, t); a = ads.load("ads.json", {})["ads"][-1]; s.assertEqual((a["w"], a["h"], a["dur"], a["words"]), (360, 640, 3, "she said it")); s.assertTrue((ads.V / "2234567890_sheet.jpg").exists())
            ads.save("new_sort.json", {"2234567890": {"format": "Pixar", "worth": "Yes", "why": "w", "change": "c", "score": 80}}); s.assertIn("1 new ads", cli(ads, "finish")[1]); s.assertEqual(ads.feed()["ads"][0]["format"], "Pixar")
        finally: ads.Path.home, ads.get, ads.HEAR = keep, real, hear
    def test_5b_the_rest_of_the_page(s):
        put = lambda kind, key, name, body=b"x", code=200: s.up(f"/api/upload?kind={kind}&key={key}&name={name}", body, code)
        h = s.home(); s.assertGreater(len(h["rules"]), 60); s.assertTrue(all(set(r) == {"step", "lock", "text"} for r in h["rules"])); cli(desk, "people", "Edwin Test", "Dexter Test"); s.assertEqual(s.home()["people"], ["Edwin Test", "Dexter Test"])
        s.go("/api/learn", {"text": "no cats"}); t = cli(desk, "learn", "list")[1]; s.assertIn("no cats", t); s.assertIn("Dry Ovia powder is pink", t); s.go("/api/learn", {"drop": s.home()["learnings"][0]["id"]}); s.assertEqual(s.home()["learnings"], [])
        desk.set_me(sheet="Edwin"); f = lambda n, v: {"gid": "9", "name": n, "display_value": v}; T = lambda g, who, strat: {"gid": g, "name": f"BATCH#{1800 + int(g)} - Ad {g}", "assignee": {"gid": "7" + g, "name": who}, "custom_fields": [f("Status", "In Progress"), f("Strategist", strat), f("BRIEF LINK", "https://docs.google.com/b"), f("NAMING SCHEME", f"BATCH#{1800 + int(g)}-Edwin_Edwin_Ad{g}_IMIT")]}
        raw = TMP / "b.json"; raw.write_text(json.dumps({"data": [T("1", "Edwin Test", "Mia"), T("2", "Dexter Test", "Edwin"), T("3", "Dexter Test", "Mia")]})); s.assertEqual(cli(board, "asana", raw)[0], 0)
        R = {r["key"]: r["ad"]["role"] for r in s.home()["rows"] if r["ad"]}; s.assertEqual(R, {"B1801": "editor", "B1802": "strategist"}); s.go("/api/start", {"what": "batch", "key": "B1802", "format": "soap"}, 400)
        s.go("/api/start", {"what": "brief", "key": "B1801"}); n, t = s.next(); s.assertIn("docs.google.com/b", t); b = TMP / "brief.txt"; b.write_text("HOOK. Hi."); cli(desk, "brief", "B1801", b); cli(desk, "done", n, "ok"); s.assertEqual(json.loads(call(s.p, "GET", "/api/batch/B1801")[1])["more"]["brief"], "HOOK. Hi.")
        put("final", "B1801", "a.exe", code=400); put("final", "../x", "a.mp4", code=400); put("final", "B1801", "my%20edit.mp4"); put("person", "B1801", "anna.png"); s.go("/api/ready", {"key": "B1801"}); m = json.loads(call(s.p, "GET", "/api/batch/B1801")[1])["more"]; s.assertEqual(m["ready"], ["BATCH#1801-Edwin_Edwin_Ad1_IMIT-v1.mp4"]); s.assertEqual(call(s.p, "GET", m["final"][0]["url"])[0], 200)
        u = "https://next.frame.io/project/" + "a" * 36 + "/" + "b" * 36; s.go("/api/frameio", {"key": "B1801", "url": "https://evil.example/" + u}, 400); s.go("/api/frameio", {"key": "B1801", "url": u[:-37]}, 400); s.go("/api/frameio", {"key": "B1801", "url": u + "?x=1"}); s.assertEqual(json.loads(call(s.p, "GET", "/api/batch/B1801")[1])["more"]["link"], u); s.assertEqual(cli(desk, "frameio", "B1801", u)[0], 0)
        s.assertNotEqual(cli(desk, "asana", "B1801", "Editing")[0], 0); s.assertEqual(cli(desk, "asana", "B1801", "Pending Review")[0], 0); s.assertEqual(next(r for r in s.home()["rows"] if r["key"] == "B1801")["ad"]["asana_status"], "Pending Review"); cli(desk, "asana", "B1801", "In Progress")
        # launching: refused without the second yes, for a batch they only wrote, or when switched off; else one press for that one batch
        s.assertTrue(s.home()["launch"]); s.go("/api/start", {"what": "launch", "key": "B1801"}, 400); s.go("/api/start", {"what": "launch", "key": "B1801", "sure": "yes"}, 400); s.go("/api/start", {"what": "launch", "key": "B1802", "sure": True}, 400)
        board.LAUNCH = False; s.go("/api/start", {"what": "launch", "key": "B1801", "sure": True}, 400); board.LAUNCH = True
        ck, COOKIE[0] = COOKIE[0], ""; s.go("/api/start", {"what": "launch", "key": "B1801", "sure": True}, 401); COOKIE[0] = ck
        s.go("/api/start", {"what": "launch", "key": "B1801", "sure": True}); n, t = s.next(); s.assertIn("READY TO LAUNCH for batch B1801 only", t); s.assertIn("(1 videos)", t); s.go("/api/start", {"what": "launch", "key": "B1801", "sure": True}, 400); cli(desk, "step", n, "checking", "Looking"); s.assertEqual(s.home()["presses"]["launch B1801"]["note"], "checking|Looking"); cli(desk, "done", n, "ok")
        s.go("/api/start", {"what": "batch", "key": "B1801", "format": "talking"}); n, t = s.next(); s.assertIn("ovia-ad:talking", t); s.assertIn("anna.png", t); s.assertIn("word for word", t); cli(desk, "handed", n, "local_5")
        p = put("note", "B1801", "look.png"); cli(ovia, "new", "B1801", "--format", "talking"); s.go("/api/note", {"batch": "B1801", "key": "ALL", "text": "like this", "images": [p["name"]]}); s.assertIn(p["name"], cli(ovia, "notes", "B1801")[1]); s.go("/api/start", {"what": "bonus", "key": "B1801", "note": "her hand"}); n, t = s.next(); s.assertIn("ONE bonus clip", t); cli(desk, "handed", n, "local_5")
        s.go("/api/start", {"what": "write", "format": "soap"}, 400); s.go("/api/start", {"what": "write", "format": "soap", "url": "http://x"}, 400); put("ref", "NEW", "ad.mp4"); s.go("/api/start", {"what": "write", "format": "talking", "file": "ad.mp4"}); n, t = s.next(); s.assertIn("ad.mp4", t); cli(desk, "done", n, "ok")
        s.go("/api/start", {"what": "ideas", "note": "fakes"}); n, t = s.next(); s.assertIn("fakes", t); j = TMP / "i.json"; j.write_text(json.dumps({"ideas": [{"title": "x", "format": "soap", "url": "javascript:1"}]})); s.assertEqual(cli(desk, "ideas", j)[0], 1); j.write_text(json.dumps({"angle": "fakes", "ideas": [{"title": "x", "format": "soap", "url": "https://x.com"}]})); s.assertEqual(cli(desk, "ideas", j)[0], 0); cli(desk, "done", n, "ok")
        j.write_text(json.dumps({"rows": [{"batch": "1801", "title": "x", "spend": 12.5, "roas": "bad"}]})); cli(desk, "results", j); h = s.home(); s.assertEqual((h["results"]["rows"][0]["spend"], h["results"]["rows"][0]["roas"]), (12.5, None)); s.assertEqual(h["ideas"][0]["angle"], "fakes")
        a = desk.read("asana.json", {}); old = time.strftime("%Y-%m-%d", time.localtime(time.time() - 9 * 86400)); a.setdefault("ads", []).extend([{"batch": "1790", "title": "old one", "format": "soap", "asana_status": "Launched", "day_launched": old, "naming_scheme": "BATCH#1790"}, {"batch": "1791", "title": "new one", "asana_status": "Launched", "day_launched": time.strftime("%Y-%m-%d")}]); desk.write("asana.json", a)
        s.assertEqual([r["batch"] for r in desk.verdicts_due()], ["1790"]); s.assertEqual([desk.verdict_of(*x) for x in ((30, 0, 0, 1.0), (200, 0, 0, 1.0), (400, 2, 0.4, 1.0), (400, 9, 1.4, 1.0), (200, 3, 0.9, 1.0), (400, 9, 1.4, None))], ["TOO EARLY", "LOSER", "LOSER", "WINNER", "PROMISING", "PROMISING"])
        s.go("/api/start", {"what": "verdicts"}); n, t = s.next(); s.assertIn("Day-7 verdicts", t); cli(desk, "verdicts", "save", "--batch", "1790", "--spend", "400", "--purchases", "9", "--roas", "1.4", "--avg", "1.0", "--lesson", "the test lesson"); cli(desk, "done", n, "ok")
        h = s.home(); s.assertEqual((h["verdicts"]["list"][0]["verdict"], h["verdicts"]["due"]), ("WINNER", 0)); s.assertIn("the test lesson", h["learnings"][0]["text"])
        for p in ("/up/../KIE_KEY.txt", "/up/%2e%2e/KIE_KEY.txt", "/file/KIE_KEY.txt", "/up/B1801/final/../../../KIE_KEY.txt"): s.assertEqual(call(s.p, "GET", p)[0], 404)
    def test_6_listening(s):
        s.assertEqual(s.home()["claude"], "no"); desk.press("pull", "ASANA"); s.assertIn("PRESS", desk.wait(0.001)); s.assertEqual(s.home()["claude"], "yes"); s.assertIn("1 open", cli(desk, "presses")[1])

if __name__ == "__main__":
    try: unittest.main(verbosity=1)
    finally: shutil.rmtree(TMP, ignore_errors=True)
