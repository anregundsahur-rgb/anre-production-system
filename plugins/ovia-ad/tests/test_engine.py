"""Free test of the whole engine against a fake Kie. No network, no credits.  python3 tests/test_engine.py"""
import importlib.util, io, json, os, shutil, subprocess, sys, tempfile, threading, types, unittest, urllib.error
from contextlib import redirect_stdout
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="ovia test ")); os.environ["OVIA_ADS_HOME"] = str(TMP); os.environ["KIE_API_KEY"] = "fake"
guard = types.ModuleType("kieguard"); guard.charge = lambda m, i: None; sys.modules["kieguard"] = guard   # never touch a real ledger
spec = importlib.util.spec_from_file_location("ovia", Path(__file__).resolve().parent.parent / "scripts" / "ovia.py")
ov = importlib.util.module_from_spec(spec); spec.loader.exec_module(ov)
ov.time = types.SimpleNamespace(sleep=lambda s: None, time=__import__("time").time, strftime=__import__("time").strftime)

class Kie:
    """Counts every paid job and can be told to misbehave."""
    def __init__(s): s.jobs, s.mode, s.lock, s.down = [], None, threading.Lock(), False
    def req(s, url, data=None, timeout=0):
        if "file-base64-upload" in url:
            if s.mode == "upload": raise OSError("no internet")
            return {"data": {"downloadUrl": "http://x/" + data["fileName"]}}
        if url.endswith("createTask"):
            if s.mode == "broke": return {"code": 402, "msg": "credits"}
            with s.lock: s.jobs.append(data); n = len(s.jobs)
            if s.mode == "silent": raise TimeoutError("timed out")
            return {"code": 200, "data": {"taskId": f"t{n}"}}
        if "recordInfo" in url:
            if s.mode == "fail": return {"data": {"state": "fail", "failMsg": "blocked"}}
            return {"data": {"state": "success", "resultJson": json.dumps({"resultUrls": ["http://x/" + url.split("=")[1]]})}}
        return {"data": 1234}

CLIP, PNG = TMP / "clip.mp4", TMP / "p.png"
PROMPT = 'Image1 is the kitchen. Image2 is DANA.\n(0-1s): wide. DANA (hurt): "You left."\nHARD CUT at 1s - (1-2s): close-up. DANA (voice-over, lips closed): "I quit."'
SCRIPT = "DANA: You left.\nDANA (V.O.): I quit."

class T(unittest.TestCase):
    n = 0
    @classmethod
    def setUpClass(c):
        PNG.write_bytes(b"png")
        if shutil.which("ffmpeg"):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=360x640:r=30:d=2", "-f", "lavfi", "-i", "sine=d=2", "-pix_fmt", "yuv420p", "-shortest", str(CLIP)], check=True)
    def setUp(s):
        T.n += 1; s.b = f"B{T.n}"; s.k = Kie(); ov.req = s.k.req
        def dl(url, out):
            if s.k.down: raise ov.Unsure("the download failed")
            Path(out).parent.mkdir(exist_ok=True); shutil.copy2(CLIP if str(out).endswith("mp4") else PNG, out)
        ov.download = dl
        s.run_("new", s.b, "--name", "BATCH#1 Test"); s.d = TMP / s.b
        (s.d / "script.txt").write_text(SCRIPT); (s.d / "director_script.md").write_text("plan")
        for k in ("KITCHEN", "DANA_FACE", "DANA"): (s.d / "prompts" / f"{k}.txt").write_text("photo")
        for k in ("H1", "LT1"): (s.d / "prompts" / f"{k}.txt").write_text(PROMPT)
        s.cfg = {"name": "BATCH#1 Test", "cast": [{"key": "DANA", "refs": ["cast/DANA_FACE.png"]}, {"key": "KITCHEN"}, {"key": "DANA_FACE"}],
                 "takes": [{"key": k, "seconds": 2, "refs": ["cast/KITCHEN.png", "cast/DANA.png"]} for k in ("H1", "LT1")],
                 "body": ["LT1", {"card": "TWO MONTHS AGO"}, "LT1"], "hooks": {"Hook1_Altar": ["H1"]}}
        s.save()
    def save(s): (s.d / "batch.json").write_text(json.dumps(s.cfg))
    def run_(s, *a):
        f = io.StringIO()
        with redirect_stdout(f): s.code = ov.main(list(a))
        s.out = f.getvalue(); return s.code
    def ready(s):
        for a in (("approve", s.b, "script"), ("cast", s.b), ("approve", s.b, "cast")): s.assertEqual(s.run_(*a), 0, s.out)
        s.k.jobs.clear()

    def test_full_run_once_each(s):
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.ready()
        s.assertEqual(s.run_("render", s.b), 0, s.out); s.assertEqual(len(s.k.jobs), 2)
        i = s.k.jobs[0]["input"]; s.assertEqual((i["resolution"], i["aspect_ratio"], i["duration"], s.k.jobs[0]["model"]), ("720P", "9:16", 2, "happywan/video-prime"))
        s.run_("render", s.b); s.assertEqual(len(s.k.jobs), 2, "a second render must not pay again")
        s.assertEqual(s.run_("join", s.b), 0, s.out)
        names = sorted(p.name for p in (s.d / "deliver").glob("*.mp4")); s.assertEqual(names, ["BATCH#1_Test_Hook1_Altar.mp4", "BATCH#1_Test_body.mp4"])
        p = subprocess.run(["ffprobe", "-v", "0", "-show_entries", "stream=width,height:format=duration", "-of", "json", str(s.d / "deliver" / names[1])], capture_output=True, text=True)
        j = json.loads(p.stdout); s.assertAlmostEqual(float(j["format"]["duration"]), 5.5, delta=0.2); s.assertEqual([x for x in j["streams"] if "width" in x][0]["height"], 1280)
    def test_face_before_sheet(s):
        s.ready(); s.assertTrue((s.d / "cast" / "DANA.png").exists())
    def test_no_yes_no_render(s):
        s.assertEqual(s.run_("cast", s.b), 1); s.assertEqual(s.run_("render", s.b), 1); s.assertEqual(s.k.jobs, [])
    def test_changed_script_needs_new_yes(s):
        s.ready(); (s.d / "director_script.md").write_text("other plan"); s.assertEqual(s.run_("render", s.b), 1); s.assertEqual(s.k.jobs, [])
    def test_changed_face_needs_new_yes(s):
        s.ready(); (s.d / "cast" / "DANA.png").write_bytes(b"other"); s.assertEqual(s.run_("render", s.b), 1); s.assertEqual(s.k.jobs, [])
    def test_cap_holds_with_parallel_jobs(s):
        s.ready(); s.run_("credits", s.b, "--raise-to", "200")          # 60 used by the cast, each take is 94: only one fits
        s.assertEqual(s.run_("render", s.b), 1); s.assertIn("over budget", s.out); s.assertEqual(s.k.jobs, [], "a plan that does not fit renders nothing")
        ov.checks, old = (lambda b, f=ov.checks: (f(b)[0], [], [])), ov.checks      # even past that check the cap itself holds
        try: s.assertEqual(s.run_("render", s.b), 1); s.assertIn("CREDIT CAP", s.out); s.assertEqual(len(s.k.jobs), 1)
        finally: ov.checks = old
    def test_total_cap(s):
        s.ready(); old = ov.TOTAL_CAP; ov.TOTAL_CAP = 1
        try: s.assertEqual(s.run_("render", s.b), 1); s.assertIn("TOTAL", s.out); s.assertEqual(s.k.jobs, [])
        finally: ov.TOTAL_CAP = old
    def test_lost_download_is_picked_up(s):
        s.ready(); s.k.down = True; s.assertEqual(s.run_("render", s.b), 1); s.k.down = False
        s.assertEqual(s.run_("render", s.b), 0, s.out); s.assertEqual(len(s.k.jobs), 2)
    def test_silent_kie_is_never_resent(s):
        s.ready(); s.k.mode = "silent"; s.run_("render", s.b); s.k.mode = None; s.assertEqual(s.run_("render", s.b), 1); s.assertIn("unsure", s.out); s.assertEqual(len(s.k.jobs), 2)
    def test_refused_job_frees_credits(s):
        for m in ("broke", "upload"):
            s.ready() if m == "broke" else None; s.k.mode = m; s.assertEqual(s.run_("render", s.b), 1)
        c = ov.db(); s.assertEqual(ov.spent(c, s.b), 60); c.close(); s.k.mode = None; s.assertEqual(s.run_("render", s.b), 0, s.out)
    def test_failed_take_not_retried(s):
        s.ready(); s.k.mode = "fail"; s.run_("render", s.b); s.k.mode = None; s.run_("render", s.b); s.assertEqual(len(s.k.jobs), 2)
        s.assertEqual(s.run_("join", s.b), 1)
    def test_fix_one_take(s):
        s.ready(); s.run_("render", s.b); s.assertEqual(s.run_("fix", s.b, "LT1", "--note", "lips moved"), 0, s.out); s.assertEqual(len(s.k.jobs), 3)
        s.assertTrue((s.d / "takes" / "LT1_v1.mp4").exists() and (s.d / "takes" / "LT1_v2.mp4").exists())
    def test_checks(s):
        def bad(text, want, sec=2):
            (s.d / "prompts" / "LT1.txt").write_text(text); s.cfg["takes"][1]["seconds"] = sec; s.save(); s.assertEqual(s.run_("check", s.b), 1, s.out); s.assertIn(want, s.out)
        bad(PROMPT.replace("You left", "You dumped"), "not word for word"); bad(PROMPT.replace("voice-over, lips closed", "voice-over"), "lips closed")
        bad(PROMPT.replace("Image2", "Image3"), "Image3"); bad(PROMPT, "2 to 45", 46); bad(PROMPT.replace("at 1s", "at 9s"), "HARD CUT")
    def test_missing_line_is_flagged(s):
        (s.d / "script.txt").write_text(SCRIPT + "\nDANA: Nobody said this one."); s.assertEqual(s.run_("check", s.b), 0); s.assertIn("Nobody said this one", s.out)
    def test_locked_example_parses(s):
        t = (Path(ov.__file__).parent.parent / "skills/soap/references/example-long-take.txt").read_text(encoding="utf-8")
        l = ov.spoken(t); s.assertIn("What the hell happened to my wife?", l[-1]); s.assertGreater(len(l), 12)
    def test_plugin_refs_exist(s):
        import re
        t = (Path(ov.__file__).parent.parent / "skills/soap/references/director.md").read_text(encoding="utf-8")
        for r in set(re.findall(r"plugin:[A-Z_]+\.png", t)): s.assertTrue(ov.ref_path(s.b, r).exists(), r)
    def test_bad_names(s):
        s.assertEqual(s.run_("new", "../evil"), 1); s.assertEqual(s.run_("new", s.b), 1)

if __name__ == "__main__":
    try: unittest.main(verbosity=1)
    finally: shutil.rmtree(TMP, ignore_errors=True)
