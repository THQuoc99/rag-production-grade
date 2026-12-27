"""Offline workflow/proof tests in disposable Git repositories, Python 3.10+."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


class ProofTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Path(tmp.name) / "trial"
        self.app.mkdir()
        (self.app / "tools").mkdir()
        for f in ["vibe.py", "skill_manager.py", "proof.py"]:
            shutil.copyfile(ROOT / "tools" / f, self.app / "tools" / f)
        self.git("init", "-q")
        self.git("config", "user.name", "Local Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.app / "product.py").write_text("value = 0\n")
        (self.app / "test.py").write_text("from product import value\nassert value == 1, 'incorrect_result'\nprint('case_ok')\n")
        self.commit("base")

    def git(self, *argv):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", *argv], cwd=self.app, env=env, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def commit(self, message):
        self.git("add", ".")
        self.git("-c", "commit.gpgsign=false", "commit", "-q", "-m", message)

    def cli(self, *args, rc=0):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        result = subprocess.run([PYTHON, "tools/vibe.py", "proof", *args],
                                cwd=self.app, capture_output=True, encoding="utf-8",
                                env={**env, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(rc, result.returncode, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def stage(self, name, marker="case_ok", rc=0, arg="test.py", task="T-101"):
        return self.cli("run", task, name, marker, "--", PYTHON, "-B", arg, rc=rc)

    def fix(self):
        (self.app / "product.py").write_text("value = 1\n")
        self.commit("fix")

    def all_green(self):
        for name in ("green", "live", "regression"):
            self.stage(name)

    def test_correct_then_new_head(self):
        self.stage("red", "AssertionError: incorrect_result")
        self.fix()
        self.all_green()
        self.cli("check", "T-101", "bug")
        self.cli("check", "T-101", "feature", rc=2)
        (self.app / "note").write_text("new")
        self.cli("check", "T-101", "bug", rc=2)
        self.commit("next")
        self.assertIn("đã đổi", self.cli("check", "T-101", "bug", rc=2))

    def test_other_command(self):
        self.stage("red", "incorrect_result")
        self.fix()
        self.all_green()
        self.stage("green", arg="./test.py")
        self.assertIn("đã đổi", self.cli("check", "T-101", "bug", rc=2))

    def test_bad_marker_and_exit(self):
        self.stage("red", "false_alarm", rc=2)
        self.stage("green", "incorrect_result", rc=2)
        self.fix()
        self.stage("red", "case_ok", rc=2)

    def test_missing_receipt(self):
        self.fix()
        self.all_green()
        self.cli("check", "T-101", "feature")
        self.cli("check", "T-101", "bug", rc=2)
        self.cli("check", "T-102", "feature", rc=2)

    def test_failed_retry(self):
        self.fix()
        self.all_green()
        self.stage("live", "wrong", rc=2)
        self.cli("check", "T-101", "feature", rc=2)

    def test_redone_after_green(self):
        self.stage("red", "incorrect_result")
        self.fix()
        self.all_green()
        (self.app / "product.py").write_text("value = 0\n")
        self.stage("red", "incorrect_result")
        (self.app / "product.py").write_text("value = 1\n")
        self.cli("check", "T-101", "bug", rc=2)

    def test_task_paths(self):
        self.stage("red", "incorrect_result", rc=2, task="../bad")
        self.cli("check", "../../outside", "bug", rc=2)


class ProjectTests(unittest.TestCase):
    def test_api_eval(self):
        with tempfile.TemporaryDirectory() as d:
            import json
            target = Path(d)
            for name in [*json.loads((ROOT / "tools/manifest.json").read_text()), "tools/manifest.json"]:
                (target / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target / name)
            path = target / "evals/cases.csv"
            with path.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            for row in rows:
                if row["category"] == "ui":
                    row["category"] = "api"
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            result = subprocess.run([PYTHON, "tools/vibe.py", "check"], cwd=target,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_roles(self):
        for route, skill in [("triage", "triage-feedback"), ("independent", "independent-verification"),
                             ("handoff", "bounded-run")]:
            result = subprocess.run([PYTHON, "tools/vibe.py", "skills", "route", route],
                                    cwd=ROOT, text=True, check=True, capture_output=True)
            self.assertIn("/" + skill + "/", result.stdout)
            self.assertNotIn("implement-feature", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
