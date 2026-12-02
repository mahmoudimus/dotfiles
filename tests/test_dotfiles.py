#!/usr/bin/env python3
"""Smoke tests for the stow-managed dotfiles."""

import io
import os
import re
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DotfilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()

        archive = subprocess.check_output(
            ["git", "-C", str(ROOT), "archive", "HEAD"]
        )
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            try:
                tar.extractall(self.repo, filter="data")
            except TypeError:  # Python < 3.12
                tar.extractall(self.repo)

    def tearDown(self):
        self.tmp.cleanup()

    def test_shell_syntax(self):
        for script in ("install", "bootstrap"):
            subprocess.run(
                ["bash", "-n", str(ROOT / script)],
                check=True,
            )

    def test_no_private_keys_tracked(self):
        files = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files"], text=True
        ).splitlines()
        offenders = [f for f in files if re.search(r"(^|/)id_(rsa|ed25519)$", f)]
        self.assertEqual(offenders, [], f"private keys tracked: {offenders}")

    def test_linux_package_stows(self):
        subprocess.run(
            [
                "stow",
                "-R",
                "--dir",
                str(self.repo),
                "--target",
                str(self.home),
                "linux",
            ],
            check=True,
        )

        ssh_dir = self.home / ".ssh"
        self.assertTrue(ssh_dir.is_symlink(), "~/.ssh should be a stow symlink")

        config = (ssh_dir / "config").read_text()
        self.assertIn("Host github.com", config)
        self.assertIn("StrictHostKeyChecking accept-new", config)
        self.assertNotIn("StrictHostKeyChecking no", config)

        authorized_keys = ssh_dir / "authorized_keys"
        self.assertTrue(authorized_keys.is_file())
        self.assertGreater(len(authorized_keys.read_text().strip()), 0)

    def test_install_rejects_unknown_group(self):
        env = os.environ.copy()
        env["HOME"] = str(self.home)
        result = subprocess.run(
            [str(ROOT / "install"), "nonsense"],
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
