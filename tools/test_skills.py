"""Offline regression tests. Run with python tools/test_skills.py."""
from pathlib import Path
import tempfile
import json
import shutil
import io
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

sys.dont_write_bytecode = True
import skill_manager as sm


class Skills(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.root.mkdir()
        for name in (".agents", "templates", "docs"):
            shutil.copytree(sm.ROOT / name, self.root / name)
        for name in [sm.REG, sm.LOCK]:
            shutil.copyfile(sm.ROOT / name, self.root / name)
        base = patch.object(sm, "ROOT", self.root)
        base.start()
        self.addCleanup(base.stop)
        fetch = patch.object(sm, "fetch", side_effect=AssertionError("offline suite"))
        self.fetch = fetch.start()
        self.addCleanup(fetch.stop)
        self.name = "fastapi-development"
        self.dest = self.root / sm.BASE / self.name
        self.original = (self.root / sm.LOCK).read_bytes()

    def call(self, action, **kwargs):
        output = io.StringIO()
        with redirect_stdout(output):
            sm.run(SimpleNamespace(action=action, **kwargs))
        return output.getvalue()

    def install(self, *names):
        return self.call("install", names=names, approve=sm.selection(names)[1], ref="TEST-ONLY")

    def test_empty_spec_and_stack(self):
        self.assertNotIn("ĐỀ XUẤT", self.call("plan", text=""))
        (self.root / "docs/spec.md").write_text("FastAPI PostgreSQL RAG Next.js", encoding="utf-8")
        result = self.call("plan", text="")
        for name in [self.name, "postgresql-design", "rag-engineering", "react-nextjs"]:
            self.assertIn(name, result)
        self.assertNotIn("redis-caching", result)
        self.assertFalse(self.dest.exists())

    def test_inspect_only(self):
        result = self.call("inspect", names=[self.name], show=True)
        self.assertIn("Mã đối chiếu", result)
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.original, (self.root / sm.LOCK).read_bytes())

    def test_approved_subset_only(self):
        token = sm.selection([self.name])[1]
        with self.assertRaises(ValueError):
            self.call("install", names=[self.name, "tdd"], approve=token, ref="TEST-ONLY")
        self.assertFalse(self.dest.exists())
        self.fetch.assert_not_called()

    def test_idempotent_install_and_routing(self):
        self.install(self.name)
        self.assertTrue((self.dest / "SKILL.md").is_file())
        self.assertIn("Đã có đủ", self.install(self.name))
        self.assertIn(self.name, self.route("api", "FastAPI"))
        self.assertNotIn(self.name, self.route("api", "GraphQL"))
        self.assertNotIn("ĐỀ XUẤT · " + self.name, self.call("plan", text="FastAPI"))

    def test_current_files_protected(self):
        self.dest.mkdir()
        path = self.dest / "SKILL.md"
        path.write_bytes(b"original")
        with self.assertRaises(ValueError):
            self.install(self.name)
        self.assertEqual(path.read_bytes(), b"original")

    def test_failed_integrity_in_batch(self):
        self.fetch.side_effect = None
        self.fetch.return_value = b"unexpected content"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.install(self.name, "tdd")
        self.assertFalse(self.dest.exists())
        self.assertFalse((self.root / sm.BASE / "tdd").exists())
        self.assertEqual(self.original, (self.root / sm.LOCK).read_bytes())

    def test_detect_drift_and_unknown_payload(self):
        self.install(self.name)
        (self.dest / "SKILL.md").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.call("audit")

    def test_extra_script(self):
        self.install(self.name)
        (self.dest / "unknown.py").write_text("pass", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "thừa"):
            self.call("audit")

    def test_rollback_on_io_error(self):
        with patch.object(sm.os, "replace", side_effect=OSError("test")):
            with self.assertRaises(OSError):
                self.install(self.name, "rag-engineering")
        self.assertFalse(self.dest.exists())
        self.assertFalse((self.root / sm.BASE / "rag-engineering").exists())
        self.assertEqual(self.original, (self.root / sm.LOCK).read_bytes())

    def test_unpinned_source_rejected(self):
        reg = sm.catalog()
        reg["optional"]["tdd"]["version"] = "main"
        (self.root / sm.REG).write_bytes(sm.encode(reg))
        with self.assertRaises(ValueError):
            self.call("list")

    def test_invalid_paths_and_unsupported_files(self):
        for value in ["../outside.md", "hook.py", "config.yaml", "/root.md"]:
            with self.subTest(path=value):
                reg = json.loads((Path(__file__).resolve().parents[1] / sm.REG).read_text(encoding="utf-8"))
                reg["optional"]["tdd"]["files"][value] = "0" * 64
                (self.root / sm.REG).write_bytes(sm.encode(reg))
                with self.assertRaises(ValueError):
                    sm.catalog()

    def route(self, task, text="", repeat=False):
        return self.call("route", task=task, text=text, risk="low", repeat=repeat, complex=False)

    def test_risk_and_research(self):
        response = self.route("feature", "đăng nhập OAuth2")
        self.assertIn("security-review", response)
        self.assertIn("high", response)
        self.assertLess(response.index("prior-art-research"), response.index("implement-feature"))
        self.assertIn("add-lint-rule", self.route("bug", repeat=True))
        self.assertNotIn("implement-feature", self.route("review"))
        self.assertIn("Chỉ đọc", self.route("review"))
        self.assertNotIn("security-review", self.route("ui", "đổi màu"))

    def test_read_only_api_review(self):
        self.install(self.name)
        result = self.route("review", "FastAPI")
        self.assertIn(self.name, result)
        self.assertIn("security-review", result)
        self.assertIn("Chỉ đọc", result)
        self.assertNotIn("implement-feature", result)
        self.assertIn("security-review", self.route("bug", "RAG"))

    def test_all_six_bundles(self):
        names = [n for n, row in sm.catalog()["optional"].items() if row["kind"] == "bundled"]
        self.install(*names)
        self.assertTrue(set(names).issubset(sm.audit(False)))
        self.fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
