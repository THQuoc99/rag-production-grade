"""Run from a clean distribution: python tools/test_workflow.py."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StarterTests(unittest.TestCase):
    def call(self, cwd, *args, code=0):
        result = subprocess.run([sys.executable, "tools/vibe.py", *args], cwd=cwd,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def setUp(self):
        ctx = tempfile.TemporaryDirectory()
        self.addCleanup(ctx.cleanup)
        self.repo = Path(ctx.name) / "Ứng dụng thử"
        self.call(ROOT, "init", str(self.repo), "--apply")
        self.questions = self.repo / "docs/questions.md"
        self.spec = self.repo / "docs/spec.md"
        self.cmd = ("scaffold", "--profile", "fastapi")

    def route(self, source):
        self.questions.write_text(
            self.questions.read_text(encoding="utf-8").replace(
                "| MỞ | — | Chọn hướng", f"| CHỐT | {source} | Chọn hướng"),
            encoding="utf-8")

    def confirm(self):
        self.spec.write_text(
            self.spec.read_text(encoding="utf-8").replace(
                "| NHÁP |", "| ĐÃ CHỐT |").replace("| Căn cứ xác nhận | — |",
                "| Căn cứ xác nhận | Dữ liệu thử, đã chốt FastAPI |"), encoding="utf-8")

    def test_unknown_and_preview(self):
        self.assertIn("Bạn đã có SPEC", self.call(self.repo, "intake"))
        self.assertIn("src/app/main.py", self.call(self.repo, *self.cmd))
        self.call(self.repo, *self.cmd, "--apply", code=2)
        self.assertFalse((self.repo / "src").exists())

    def test_spec_path(self):
        self.route("SPEC · bản thử 0.4")
        self.assertIn("A · Đọc SPEC", self.call(self.repo, "intake"))
        self.call(self.repo, *self.cmd, "--apply", code=2)
        self.confirm()
        self.call(self.repo, *self.cmd, "--apply")
        self.assertFalse((self.repo / "Dockerfile").exists())
        self.assertIn("Đã tạo 0", self.call(self.repo, *self.cmd, "--apply"))

    def test_idea_and_pending_questions(self):
        self.route("IDEA · ý tưởng thử")
        row = "| Q-001 | P0 | Có lưu không? | Giữ trong phiên để demo | Lưu theo tài khoản cần quyền | MỞ | — | REQ-001 |"
        self.questions.write_text(self.questions.read_text(encoding="utf-8").replace(
            "\n\nChèn từng", "\n" + row + "\n\nChèn từng"), encoding="utf-8")
        self.confirm()
        pending = self.call(self.repo, "intake")
        self.assertIn("B · Tạo SPEC", pending)
        self.assertIn("Giữ trong phiên", pending)
        self.call(self.repo, *self.cmd, "--apply", code=2)
        s = self.questions.read_text(encoding="utf-8")
        self.questions.write_text(s.replace("Giữ trong phiên để demo", "—"), encoding="utf-8")
        self.assertIn("đề xuất", self.call(self.repo, "check", code=2))
        self.questions.write_text(s.replace("| MỞ | — |", "| CHỐT | Theo phản hồi 2 · chỉ trong phiên |"),
                                  encoding="utf-8")
        self.call(self.repo, *self.cmd, "--docker", "--apply")
        self.assertTrue((self.repo / "compose.yaml").exists())
        self.assertIn("Đã ghi nhận", self.call(self.repo, "intake"))

    def test_conflict_does_not_write(self):
        self.route("SPEC · ví dụ")
        self.confirm()
        path = self.repo / "requirements.txt"
        path.write_text("keep\n", encoding="utf-8")
        self.call(self.repo, *self.cmd, "--apply", code=2)
        self.assertEqual(path.read_text(encoding="utf-8"), "keep\n")
        self.assertFalse((self.repo / ".env.example").exists())

    def test_untrusted_template_path(self):
        path = self.repo / "templates/fastapi.json"
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec["../escape.txt"] = "x"
        path.write_text(json.dumps(spec), encoding="utf-8")
        self.call(self.repo, *self.cmd, code=2)
        self.assertFalse((self.repo.parent / "escape.txt").exists())

    def test_no_source_for_confirmation(self):
        self.route("IDEA · ví dụ")
        self.spec.write_text(self.spec.read_text(encoding="utf-8").replace(
            "| NHÁP |", "| ĐÃ CHỐT |"), encoding="utf-8")
        self.assertIn("Căn cứ xác nhận", self.call(self.repo, "intake", code=2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
