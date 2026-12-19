"""Exercise portable installations, collisions, and end-to-end CLI behavior."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills"


class InstalledTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name) / "审计 工作目录"
        self.cwd.mkdir()
        self.base = self.cwd / ".agents" / "skills"
        shutil.copytree(ROOT, self.base)
        self.v = self.base / "vlm-claim-evidence-mapper"
        self.map = self.v / "examples" / "mapping.json"
        self.validate = self.v / "scripts" / "validate_mapping.py"
        self.j = self.base / "judge-bias-auditor"
        self.audit = self.j / "scripts" / "audit_judge.py"

    def cli(self, *args, code=0):
        r = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=self.cwd,
                           capture_output=True, encoding="utf8", env=dict(os.environ, PYTHONUTF8="1"))
        self.assertEqual(r.returncode, code, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout

    def test_collision(self):
        before = self.map.read_bytes()
        for force in ([], ["--force"]):
            self.cli(self.validate, self.map, "--markdown", self.map, *force, code=2)
        self.assertEqual(before, self.map.read_bytes())

    def test_hardlink_alias(self):
        alias = self.cwd / "alias.md"
        try:
            os.link(self.map, alias)
        except OSError:
            self.skipTest("hardlinks unavailable")
        self.cli(self.validate, self.map, "--markdown", alias, "--force", code=2)

    def test_existing_reports(self):
        out = self.cwd / "out"
        out.mkdir()
        saved = out / "audit_table.tex"
        saved.write_bytes(b"keep")
        args = [self.audit, self.j / "examples" / "pairwise_biased.jsonl",
                "--mode", "pairwise", "--out", out]
        self.cli(*args, code=2)
        self.assertEqual(saved.read_bytes(), b"keep")
        self.assertFalse((out / "audit_summary.json").exists())
        self.cli(*args, "--force")
        self.assertNotEqual(saved.read_bytes(), b"keep")

    def test_install_and_align(self):
        self.cli(self.v / "scripts" / "blind_check.py", "--prompt", "Describe the scene.",
                 "--mode", "text", "--runs", 2, "--mock", "--out", "control.json")
        args = [self.validate, self.map, "--blind", "control.json"]
        self.cli(*args, "--prepare-alignment", "review.json")
        path = self.cwd / "review.json"
        review = json.loads(path.read_text(encoding="utf8"))
        review["method"] = "human"
        for run in review["runs"]:
            for i, item in enumerate(run["alignments"]):
                item.update(relation="entailed" if i == 3 else "not_mentioned",
                            rationale="Only the star is mentioned.")
        path.write_text(json.dumps(review), encoding="utf8")
        result = json.loads(self.cli(*args, "--alignment", path, "--markdown", "result.md"))
        self.assertEqual(len(result["run_results"]), 2)
        self.assertTrue((self.cwd / "result.md").exists())
        self.assertFalse((self.v / "result.md").exists())

    def test_stratification(self):
        path = self.cwd / "ratings.csv"
        header = "task,quality,id,response,score\n"
        path.write_text(header + "a,1,x,text,2\na,1,x,text,3\nb,2,y,abc,4\n", encoding="utf8")
        args = [self.audit, path, "--mode", "pointwise", "--stratify", "task",
                "--stratify", "quality"]
        self.cli(*args)
        result = json.loads((self.cwd / "audit/audit_summary.json").read_text(encoding="utf8"))
        self.assertEqual(len(result["strata"]), 2)
        path.write_text(header + "a,1,x,text,2\nb,2,x,text,2\n", encoding="utf8")
        self.cli(*args, "--force", code=2)

    def test_all_host_directories(self):
        for folder in (".agents", ".claude", ".cursor"):
            root = self.cwd / folder / "skills"
            if root != self.base:
                shutil.copytree(self.base, root)
            for skill, script in [(self.v, self.validate), (self.j, self.audit)]:
                installed = root / skill.name
                self.assertIn("name: " + skill.name,
                              (installed / "SKILL.md").read_text(encoding="utf8"))
                self.assertIn("usage:", self.cli(installed / "scripts" / script.name, "--help"))

    def test_symlink_alias(self):
        alias = self.cwd / "symbolic.md"
        try:
            alias.symlink_to(self.map)
        except OSError as error:
            # Windows without Developer Mode allows directory junctions, not file symlinks.
            if os.name != "nt" or getattr(error, "winerror", None) != 1314:
                raise
            directory = self.cwd / "alias"
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                            "New-Item -ItemType Junction -Path $env:TEST_ALIAS "
                            "-Target $env:TEST_TARGET -ErrorAction Stop | Out-Null"],
                           env=dict(os.environ, TEST_ALIAS=str(directory), TEST_TARGET=str(self.map.parent)),
                           check=True)
            self.addCleanup(directory.rmdir)
            alias = directory / self.map.name
        self.assertTrue(alias.samefile(self.map))
        self.cli(self.validate, self.map, "--markdown", alias, "--force", code=2)

    def test_demo_outputs(self):
        for mode, file in [("pairwise", "pairwise_biased"), ("pointwise", "pointwise_runs")]:
            ex = self.j / "examples"
            extra = ["--score-min", "0", "--score-max", "15"] if mode == "pointwise" else []
            self.cli(self.audit, ex / (file + ".jsonl"), "--mode", mode, "--bootstrap", "500",
                     "--out", mode, *extra)
            for filename in ("audit_report.md", "audit_table.tex"):
                self.assertEqual((ex / mode / filename).read_text(encoding="utf8"),
                                 (self.cwd / mode / filename).read_text(encoding="utf8"))
        ex = self.v / "examples"
        self.cli(self.validate, self.map, "--blind", ex / "blind.json",
                 "--alignment", ex / "alignment.json", "--markdown", "check.md")
        self.assertEqual((self.cwd / "check.md").read_text(encoding="utf8"),
                         (ex / "report.md").read_text(encoding="utf8"))
