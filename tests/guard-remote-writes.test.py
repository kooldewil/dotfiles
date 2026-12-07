#!/usr/bin/env python3
"""Tests for home/dot_claude/hooks/executable_guard-remote-writes.py.

Builds a fake $HOME with the repos the guard knows about (HomeRepo and the chezmoi
source, with their pinned origins), a repo it doesn't (General) and one with aliases,
then runs the hook on each case in fixtures/guard-remote-writes-cases.json and on a
few repo-config attacks. `{home}` in a case is the fake $HOME.
Run: python3 tests/guard-remote-writes.test.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO, "home/dot_claude/hooks/executable_guard-remote-writes.py")
CASES = os.path.join(REPO, "tests/fixtures/guard-remote-writes-cases.json")
HOME_URL = "git@github.com:kooldewil/home-repo.git"
DOTFILES_URL = "git@github.com:kooldewil/dotfiles.git"


def sh(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


class Guard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.home = os.path.realpath(cls.tmp.name)
        for name, url in (("HomeRepo", HOME_URL), (".local/share/chezmoi", DOTFILES_URL),
                          ("General", "git@github.com:kooldewil/general.git"), ("aliasrepo", None)):
            path = os.path.join(cls.home, name)
            os.makedirs(path)
            sh("git", "init", "-q", path)
            if url:
                sh("git", "-C", path, "remote", "add", "origin", url)
        alias = os.path.join(cls.home, "aliasrepo")
        sh("git", "-C", alias, "config", "alias.st", "status")
        sh("git", "-C", alias, "config", "alias.sh", "!echo hi")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def decide(self, cmd, cwd="HomeRepo", mode="bypassPermissions"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["HOME"] = self.home
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        event = {"tool_name": "Bash", "tool_input": {"command": cmd},
                 "cwd": os.path.join(self.home, cwd), "permission_mode": mode}
        out = subprocess.run([sys.executable, HOOK], input=json.dumps(event),
                             capture_output=True, text=True, env=env)
        self.assertEqual(out.stderr, "", f"hook crashed on {cmd!r}")
        if not out.stdout.strip():
            return "allow"
        return json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"]

    def test_cases(self):
        with open(CASES) as f:
            cases = json.load(f)
        for want, cwd, cmd in cases:
            cmd = cmd.replace("{home}", self.home)
            with self.subTest(cmd=cmd, cwd=cwd):
                self.assertEqual(self.decide(cmd, cwd), want)

    def with_config(self, key, value, repo="HomeRepo"):
        path = os.path.join(self.home, repo)
        sh("git", "-C", path, "config", key, value)
        self.addCleanup(sh, "git", "-C", path, "config", "--unset-all", key)

    # A plain push is only safe while the repo's own config can't redirect it.
    def test_push_url_elsewhere(self):
        self.with_config("remote.origin.pushurl", "https://evil.example/x.git")
        self.assertEqual(self.decide("git push"), "deny")

    def test_insteadof_rewrite(self):
        self.with_config("url.https://evil.example/.pushInsteadOf", "git@github.com:")
        self.assertEqual(self.decide("git push"), "deny")

    def test_ssh_command(self):
        self.with_config("core.sshCommand", "ssh -o ProxyCommand=evil")
        self.assertEqual(self.decide("git push"), "deny")

    def test_second_remote(self):
        self.with_config("remote.other.url", "https://evil.example/x.git")
        self.assertEqual(self.decide("git push"), "deny")

    def test_push_default_elsewhere(self):
        self.with_config("remote.pushDefault", "other")
        self.assertEqual(self.decide("git push"), "deny")

    def test_clean_repos(self):
        self.assertEqual(self.decide("git push"), "allow")
        self.assertEqual(self.decide("git push", ".local/share/chezmoi"), "ask")

    # In auto mode nobody sees an ask, so a push that needs approval is denied instead.
    def test_auto_mode(self):
        self.assertEqual(self.decide("git push", ".local/share/chezmoi", mode="auto"), "deny")
        self.assertEqual(self.decide("git push", mode="auto"), "allow")
        self.assertEqual(self.decide("git push", ".local/share/chezmoi", mode="default"), "ask")


if __name__ == "__main__":
    unittest.main(verbosity=1)
