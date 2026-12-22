"""Offline tests on synthetic projects. No service credentials or paid operations."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import install

sys.path.insert(0, str(install.SOURCE / "scripts"))
import make_srt
import studio


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.journal = self.root / "ReelProjects"

    def start(self, mode="full", project="sample"):
        return studio.run(self.journal, project, dict(op="init", brief="Offline test", mode=mode))

    def event(self, rev, op, project="sample", **kwargs):
        return studio.run(self.journal, project, dict(op=op, rev=rev, **kwargs))

    def test_install_locations_and_idempotence(self):
        for client, folder in (("codex", ".agents"), ("claude", ".claude"),
                               ("gemini", ".gemini"), ("copilot", ".github")):
            loc = self.root / folder / "skills/horror-reel"
            install.install(client, self.root, preview=True)
            self.assertFalse(loc.exists())
            install.install(client, self.root)
            self.assertEqual(set(install.FILES), {f.relative_to(loc).as_posix()
                             for f in loc.rglob("*") if f.is_file()})
            self.assertIn("Already installed", install.install(client, self.root))
        install.install("copilot", self.root, personal=True)
        self.assertTrue((self.root / ".copilot/skills/horror-reel/SKILL.md").is_file())

    def test_keep_local_edits(self):
        install.install("codex", self.root)
        file = self.root / ".agents/skills/horror-reel/SKILL.md"
        file.write_text("personal edit", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs"):
            install.install("codex", self.root)
        self.assertEqual(file.read_text(encoding="utf-8"), "personal edit")

    def test_resume_in_another_process(self):
        self.start()
        item = dict(title="Station", region="Test", hook="Test", source="https://example.org")
        self.event(1, "menu", items=[item])
        cmd = [sys.executable, "-X", "utf8", str(install.SOURCE / "scripts/studio.py"),
               str(self.journal), "sample"]
        before = json.loads(subprocess.check_output(cmd))
        self.assertEqual(before["menu"], [item])
        self.event(2, "pick", number=1)
        after = json.loads(subprocess.check_output(cmd))
        self.assertEqual((after["stage"], after["choice"]), ("research", item))
        with self.assertRaisesRegex(ValueError, "Stale revision"):
            self.event(2, "pick", number=1)

    def test_missing_journal_does_not_create_one(self):
        with self.assertRaisesRegex(ValueError, "Journal missing"):
            studio.run(self.journal, "sample")
        self.assertFalse(self.journal.exists())

    def test_pending_request_blocks_duplicates(self):
        self.start("voice")
        spec = dict(stage="audition", key="take-1",
                    request=dict(provider="dummy", asset="line", inputs="test-v1"))
        self.event(1, "reserve", **spec)
        self.assertEqual(studio.run(self.journal, "sample")["unresolved"], ["take-1"])
        with self.assertRaisesRegex(ValueError, "Pending jobs"):
            self.event(2, "reserve", **spec)
        self.start("voice", "second")
        with self.assertRaisesRegex(ValueError, "unsettled request"):
            self.event(1, "reserve", project="second", **spec)
        with self.assertRaisesRegex(ValueError, "still pending"):
            self.event(2, "failed", key="take-1", confirmed=False)

    def test_private_lessons_transfer(self):
        self.start("archive")
        self.event(1, "lesson", key="sound", stage="mix", state="open",
                   evidence="Loud wind", fix="Reduce wind", test="Listen on phone")
        self.start("full", "second")
        fresh = studio.run(self.journal, "second")
        self.assertEqual(fresh["lessons"][0]["state"], "open")
        self.assertEqual(fresh["done"], {})
        self.assertIsNone(fresh["choice"])

    def test_version_and_score_checks(self):
        self.start("review")
        folder = self.journal / "sample"
        # Sentinel bytes exercise journal validation only. These are not media.
        media = folder / "test.mp4"
        media.write_bytes(b"fixture")
        (folder / "audit.md").write_text("test report", encoding="utf-8")
        self.event(1, "advance", stage="master", files=[media.name])
        review = dict(stage="film-review", files=["audit.md"], independent=True,
                      verified=True, reviewed=["wrong"],
                      scores=[dict(picture=9, sound=10, sync=10, retention=10)])
        with self.assertRaisesRegex(ValueError, "Wrong reviewed version"):
            self.event(2, "advance", **review)
        review["reviewed"] = [studio.digest(media)]
        with self.assertRaisesRegex(ValueError, "Only all tens"):
            self.event(2, "advance", **review)
        media.write_bytes(b"different")
        self.assertIn("master", studio.run(self.journal, "sample")["damaged"])

    def test_hindi_srt(self):
        cues = self.root / "cues.json"
        output = self.root / "test.srt"
        cues.write_text(json.dumps([[1, 31, "कौन है?"]]), encoding="utf-8")
        self.assertEqual(make_srt.make(cues, output, 32), 1)
        self.assertIn("00:00:00,033 --> 00:00:01,033\nकौन है?", output.read_text(encoding="utf-8"))
        with self.assertRaises(FileExistsError):
            make_srt.make(cues, output, 32)
        cues.write_text(json.dumps([[1, 20, "A"], [19, 31, "B"]]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "overlap"):
            make_srt.make(cues, self.root / "bad.srt", 32)


if __name__ == "__main__":
    unittest.main()
