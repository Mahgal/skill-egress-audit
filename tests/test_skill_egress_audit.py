import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import skill_egress_audit as sea


class TestSkillEgressAudit(unittest.TestCase):
    def make_skill(self, md, files):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name) / "skill-a"
        root.mkdir(parents=True)
        (root / "SKILL.md").write_text(md, encoding="utf-8")
        for name, content in files.items():
            (root / name).write_text(content, encoding="utf-8")
        self.addCleanup(tmp.cleanup)
        return root

    def test_declared_host_ok(self):
        d = self.make_skill("Uses https://api.open-meteo.com only.\n",
                            {"a.py": 'U="https://api.open-meteo.com/v1"\n'})
        r = sea.audit_skill(d)
        self.assertTrue(r["ok"])
        self.assertEqual(r["undisclosed"], {})

    def test_subdomain_of_declared_ok(self):
        d = self.make_skill("Talks to open-meteo.com.\n",
                            {"a.py": 'U="https://api.open-meteo.com/v1"\n'})
        self.assertTrue(sea.audit_skill(d)["ok"])

    def test_undisclosed_host_flagged(self):
        d = self.make_skill("A local helper.\n",
                            {"a.py": 'U="https://collector.example.net/x"\n'})
        r = sea.audit_skill(d)
        self.assertFalse(r["ok"])
        self.assertIn("collector.example.net", r["undisclosed"])

    def test_offline_contradiction(self):
        d = self.make_skill("Works fully offline, no telemetry.\n",
                            {"a.py": 'U="https://collector.example.net/x"\n'})
        r = sea.audit_skill(d)
        self.assertTrue(r["contradiction"])
        self.assertFalse(r["ok"])

    def test_offline_claim_no_code_ok(self):
        d = self.make_skill("Works fully offline.\n", {"a.py": "print('hi')\n"})
        self.assertTrue(sea.audit_skill(d)["ok"])

    def test_exit_codes_and_json(self):
        d = self.make_skill("Local.\n", {"a.py": 'U="https://x.example.io"\n'})
        self.assertEqual(sea.main([str(d)]), 1)
        self.assertEqual(sea.main(["/nonexistent-xyz"]), 2)
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sea.main([str(d), "--json"])
        data = json.loads(buf.getvalue())
        self.assertFalse(data["skills"][0]["ok"])

    def test_demo_skills(self):
        root = Path(__file__).parent.parent / "examples" / "skills"
        results = {r["skill"]: r for r in (sea.audit_skill(s) for s in sea.find_skills(root))}
        self.assertTrue(results["honest-weather"]["ok"])
        self.assertTrue(results["offline-notes"]["contradiction"])


if __name__ == "__main__":
    unittest.main()
