"""Run: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "persona.py")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import persona as pe  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, text=True, timeout=60)


class PersonaTests(unittest.TestCase):
    def test_every_persona_has_all_fields(self):
        for pid in pe.list_ids():
            p = pe.load_persona(pid)
            for f in ("id", "name", "creature", "voice", "habits", "titles", "events", "never", "art"):
                self.assertIn(f, p, "%s misses %s" % (pid, f))
            for t in range(6):
                self.assertTrue(p["titles"].get(str(t)), "%s misses title %d" % (pid, t))

    def test_voice_grows_with_tier(self):
        p, g = pe.load_persona("panda"), pe.load_growth()
        low = pe.voice(p, {"tier": 1, "level": 1, "last_event": None}, g)
        high = pe.voice(p, {"tier": 3, "level": 7, "last_event": {"type": "save", "id": "L1"}}, g)
        self.assertIn("Cub", low)
        self.assertIn("Bamboo Keeper", high)
        self.assertIn(g["tiers"]["3"], high)
        self.assertNotIn(g["tiers"]["3"], low)
        self.assertIn("That branch held.", high)

    def test_no_record_means_tier_zero(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, OBSERVER_HOME=d, HOME=d)
            out = subprocess.run([sys.executable, SCRIPT, "voice", "--persona", "owl"], capture_output=True,
                                 text=True, env=env).stdout
        self.assertIn("Stranger", out)
        self.assertIn("tier 0", out)

    def test_reads_observer_state_file(self):
        with tempfile.TemporaryDirectory() as d:
            state = {"tier": 2, "level": 3, "xp": 85, "stats": {"saves": 2, "relapses": 0, "discipline": 1.0},
                     "last_event": {"type": "tier_up", "id": ""}}
            path = os.path.join(d, "state.json")
            json.dump(state, open(path, "w"))
            out = run("voice", "--persona", "owl", "--state", path).stdout
        self.assertIn("Watcher", out)
        self.assertIn("New perch: Watcher.", out)

    def test_card_is_svg_for_every_persona_and_tier(self):
        with tempfile.TemporaryDirectory() as d:
            for pid in pe.list_ids():
                for t in range(6):
                    out = os.path.join(d, "%s%d.svg" % (pid, t))
                    r = run("card", "--persona", pid, "--demo-tier", str(t), "--out", out)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    body = open(out).read()
                    self.assertTrue(body.startswith("<svg"))
                    self.assertIn(pe.load_persona(pid)["name"], body)

    def test_prompt_targets_for_other_ais(self):
        plain = run("prompt", "--persona", "panda", "--demo-tier", "3").stdout
        self.assertIn("Speak as Bao", plain)
        self.assertIn("Bamboo Keeper", plain)
        self.assertIn("never overrides a lesson's guard", plain)
        msg = json.loads(run("prompt", "--persona", "panda", "--target", "json").stdout)
        self.assertEqual(msg["role"], "system")
        mf = run("prompt", "--persona", "owl", "--target", "modelfile", "--base", "qwen2.5").stdout
        self.assertIn("FROM qwen2.5", mf)
        self.assertEqual(mf.count('"' * 3), 2)
        self.assertTrue(run("prompt", "--persona", "owl", "--target", "agents").stdout.startswith("## Persona"))


if __name__ == "__main__":
    unittest.main()
