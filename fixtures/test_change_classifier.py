import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / ".github/workflows/classify-changes.yml").read_text(encoding="utf-8")
code = "\n".join(line[10:] for line in source.split("          python3 - <<'PY'\n", 1)[1].split("\n          PY", 1)[0].splitlines())


class ClassifierTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.old_cwd = Path.cwd()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, self.old_cwd)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "CI fixture")
        self.git("config", "core.filemode", "true")
        self.write("README.md", "old")
        self.write("src/app.py", "x=1")
        self.commit()
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(["git", *args], stderr=subprocess.PIPE).decode().strip()

    def write(self, name, text="changed"):
        p = Path(name)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "test")

    def run_classifier(self, event="push", base=None, enabled="true", head=None):
        output = self.root / "output"
        output.write_text("")
        env = {"GITHUB_EVENT_NAME": event, "ENABLED": enabled, "BASE": self.base if base is None else base,
               "GITHUB_SHA": head or self.git("rev-parse", "HEAD"), "GITHUB_OUTPUT": str(output)}
        with patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()):
            exec(code, {})
        return output.read_text().strip() == "docs-only=true"

    def test_readme(self):
        self.write("README.md")
        self.commit()
        self.assertTrue(self.run_classifier())

    def test_docs_add_delete(self):
        self.write("docs/sub/guide.md")
        Path("README.md").unlink()
        self.commit()
        self.assertTrue(self.run_classifier())

    def test_korean_docs(self):
        self.write("docs/\ud55c\uae00.md")
        self.commit()
        self.assertTrue(self.run_classifier())

    def test_mixed(self):
        self.write("README.md")
        self.write("src/app.py")
        self.commit()
        self.assertFalse(self.run_classifier())

    def test_workflow(self):
        self.write(".github/workflows/test.yml")
        self.commit()
        self.assertFalse(self.run_classifier())

    def test_agent_instruction(self):
        self.write("docs/AGENTS.md")
        self.commit()
        self.assertFalse(self.run_classifier())

    def test_unknown_markdown(self):
        self.write("src/README.md")
        self.commit()
        self.assertFalse(self.run_classifier())

    def test_rename_code_to_doc(self):
        self.git("mv", "src/app.py", "README2.md")
        self.commit()
        self.assertFalse(self.run_classifier())

    def test_exec_mode(self):
        self.write("README.md")
        self.git("add", "README.md")
        self.git("update-index", "--chmod=+x", "README.md")
        self.git("commit", "-qm", "mode")
        self.assertFalse(self.run_classifier())

    def test_unknown_base(self):
        self.write("README.md")
        self.commit()
        self.assertFalse(self.run_classifier(base="0"*40))
        self.assertFalse(self.run_classifier(base="a"*40))
        self.assertFalse(self.run_classifier(head="b"*40))

    def test_no_changes_manual_disabled(self):
        self.assertFalse(self.run_classifier())
        self.write("README.md")
        self.commit()
        self.assertFalse(self.run_classifier(event="workflow_dispatch"))
        self.assertFalse(self.run_classifier(enabled="false"))

    def test_pr_merge_diff(self):
        self.git("checkout", "-qb", "doc-pr")
        self.write("README.md")
        self.commit()
        self.git("checkout", "--detach", self.base)
        self.git("merge", "--no-ff", "-qm", "merge", "doc-pr")
        self.assertTrue(self.run_classifier(event="pull_request"))
        self.assertFalse(self.run_classifier(event="pull_request", base="a"*40))


if __name__ == "__main__":
    unittest.main()
