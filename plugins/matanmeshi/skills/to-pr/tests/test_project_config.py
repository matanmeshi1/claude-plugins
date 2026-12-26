"""Tests for scripts/project_config.py."""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import project_config  # noqa: E402


class NormalizeRemote(unittest.TestCase):
    def test_ssh_https_and_credentials_name_one_project(self):
        expected = "github.com/Owner/Repo"
        for url in (
            "git@github.com:Owner/Repo.git",
            "https://github.com/Owner/Repo",
            "https://GitHub.com/Owner/Repo.git/",
            "https://user:token@github.com/Owner/Repo.git",
            "ssh://git@github.com/Owner/Repo.git",
        ):
            self.assertEqual(project_config.normalize_remote(url), expected, url)

    def test_keeps_a_port(self):
        self.assertEqual(project_config.normalize_remote("ssh://git@host:2222/o/r.git"), "host:2222/o/r")


class GetSet(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        os.environ["TO_PR_CONFIG"] = str(self.root / "conf" / "projects.json")
        self.addCleanup(os.environ.pop, "TO_PR_CONFIG")
        cwd = os.getcwd()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, cwd)

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = project_config.main(list(args))
        return code, out.getvalue().strip()

    def test_unset_until_set_then_shared_by_worktrees(self):
        self.assertEqual(self.run_cli("get", "track_specs"), (0, "unset"))
        self.assertEqual(self.run_cli("set", "track_specs", "false")[0], 0)
        self.assertEqual(self.run_cli("get", "track_specs"), (0, "false"))

        subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "x"], check=True,
                       env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
        worktree = self.root / "wt"
        subprocess.run(["git", "worktree", "add", "-q", str(worktree)], check=True)
        os.chdir(worktree)
        self.assertEqual(self.run_cli("get", "track_specs"), (0, "false"))

    def test_keyed_by_origin_when_there_is_one(self):
        subprocess.run(["git", "remote", "add", "origin", "git@github.com:o/r.git"], check=True)
        self.assertEqual(self.run_cli("set", "track_specs", "true")[1], "github.com/o/r: track_specs = true")

    def test_rejects_bad_usage(self):
        with redirect_stdout(io.StringIO()), unittest.mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(project_config.main(["set", "track_specs"]), 2)
            self.assertEqual(project_config.main(["get"]), 2)


if __name__ == "__main__":
    unittest.main()
