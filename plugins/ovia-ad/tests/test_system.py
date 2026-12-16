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
def call(port, m, path, body=None, **h):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10); h = {"Host": f"localhost:{port}", **{k.replace("_", "-"): v for k, v in h.items()}}
    c.request(m, path, json.dumps(body) if body is not None else None, h); r = c.getresponse(); t = r.read(); c.close(); return r.status, t, dict(r.getheaders())
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.s = board.Server(("127.0.0.1", 0), board.H); c.a = ads.Server(("127.0.0.1", 0), ads.H); c.p, c.q = c.s.server_port, c.a.server_port
        for x in (c.s, c.a): threading.Thread(target=x.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(c): [(x.shutdown(), x.server_close()) for x in (c.s, c.a)]
    def go(s, path, body, code=200): r = call(s.p, "POST", path, body, X_Ovia="1"); s.assertEqual(r[0], code, r[1]); return json.loads(r[1])
    def home(s): return json.loads(call(s.p, "GET", "/api/home")[1])
    def next(s):
        r = desk.take(); s.assertIsNotNone(r); return r["id"], desk.brief(r)
    def test_1_name_first(s):
        s.assertEqual(s.home()["name"], ""); s.go("/api/start", {"what": "pull"}, 400); s.go("/api/name", {"name": "<b>"}, 400); s.go("/api/name", {"name": "Edwin  Test"})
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
        n, t = s.next(); s.assertIn("her face", t); s.assertIn("soap script from ad " + i, t); cli(desk, "done", n, "ok"); s.assertIn("hello", cli(ads, "show", i)[1]); s.assertEqual(call(s.q, "POST", "/api/mark", {"id": i, "what": "liked", "on": True}, **O)[0], 200); s.assertEqual(call(s.q, "POST", "/api/round", {}, **O)[0], 200); n, t = s.next(); s.assertIn("one round", t); cli(desk, "done", n, "ok")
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
    def test_6_listening(s):
        s.assertEqual(s.home()["claude"], "no"); desk.press("pull", "ASANA"); s.assertIn("PRESS", desk.wait(0.001)); s.assertEqual(s.home()["claude"], "yes"); s.assertIn("1 open", cli(desk, "presses")[1])

if __name__ == "__main__":
    try: unittest.main(verbosity=1)
    finally: shutil.rmtree(TMP, ignore_errors=True)
