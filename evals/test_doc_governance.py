"""Local integration tests for standalone requirement doc initialization."""

import importlib.util
from datetime import date
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/doc-governance/scripts/init_docs.py"
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("doc_governance_init_docs", SCRIPT)
INIT_DOCS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INIT_DOCS)


class InitDocsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="doc-governance-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "project"
        self.project.mkdir()

    def run_script(self, branch="feat/example", *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.project), branch, *extra],
            capture_output=True, text=True,
        )

    def test_creates_mvp_docs_with_date_and_no_hidden_files(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        docs = self.project / "docs/feat/example"
        for name in ("index.md", "overview.md", "design.md", "decisions.md"):
            content = (docs / name).read_text(encoding="utf-8")
            self.assertIn(date.today().isoformat(), content)
            self.assertNotIn("{{date}}", content)
            self.assertIn("职责：", content)
        self.assertTrue((docs / "_scratch").is_dir())
        self.assertEqual(list((docs / "_scratch").iterdir()), [])
        self.assertFalse((docs / "module-breakdown.md").exists())
        self.assertIn(str(docs), result.stdout)
        self.assertIn("created: overview.md", result.stdout)

    def test_parallel_template_is_opt_in(self):
        result = self.run_script("feat/example", "--parallel")
        self.assertEqual(result.returncode, 0, result.stderr)
        docs = self.project / "docs/feat/example"
        self.assertTrue((docs / "module-breakdown.md").is_file())
        self.assertIn("职责：", (docs / "module-breakdown.md").read_text(encoding="utf-8"))

    def test_existing_docs_are_not_overwritten(self):
        docs = self.project / "docs/feat/example"
        docs.mkdir(parents=True)
        (docs / "overview.md").write_text("confirmed content\n", encoding="utf-8")

        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((docs / "overview.md").read_text(encoding="utf-8"), "confirmed content\n")
        self.assertIn("kept: overview.md", result.stdout)
        self.assertTrue((docs / "design.md").is_file())

    def test_symlink_docs_dir_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.project / "docs").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            INIT_DOCS.init_docs(self.project, "feat/example")
        self.assertEqual(list(outside.iterdir()), [])

    def test_invalid_branch_stops_before_creation(self):
        result = self.run_script("../escape")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.project / "docs").exists())

    def test_added_template_is_copied_without_script_changes(self):
        templates = self.root / "templates"
        (templates / "extra").mkdir(parents=True)
        (templates / "extra/new.md").write_text("New template {{date}}\n", encoding="utf-8")
        with patch.object(INIT_DOCS, "TEMPLATES", templates):
            docs, created, _ = INIT_DOCS.init_docs(self.project, "feat/example")
        self.assertIn(docs / "extra/new.md", created)
        self.assertEqual(
            (docs / "extra/new.md").read_text(encoding="utf-8"),
            f"New template {date.today().isoformat()}\n",
        )

    def test_missing_templates_stop_before_creation(self):
        with patch.object(INIT_DOCS, "TEMPLATES", self.root / "missing"):
            with self.assertRaises(ValueError):
                INIT_DOCS.init_docs(self.project, "feat/example")
        self.assertFalse((self.project / "docs").exists())


if __name__ == "__main__":
    unittest.main()
