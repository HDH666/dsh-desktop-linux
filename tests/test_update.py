"""在本地 Git 仓库模拟官方 tag、源码归档和补丁。"""
from contextlib import chdir, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/ci"))
import update_upstream as update


class UpdateTests(unittest.TestCase):
    tag = "dsh-v1.1.0-alpha.2"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", "upstream", *args], text=True).strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        Path("upstream/apps/desktop").mkdir(parents=True)
        self.git("init", "-q")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        Path("upstream/apps/desktop/package.json").write_text('{"devDependencies":{"electron":"^44.0.0"}}')
        Path("upstream/input").write_text("old\n")
        for v in ("1", "2"):
            Path("upstream/package.json").write_text('{"engines":{"node":"24"},"packageManager":"pnpm@11.'+v+'.0"}')
            self.git("add", ".")
            self.git("commit", "-qm", v)
        self.git("tag", "-a", self.tag, "-m", "annotated")
        self.old, self.new = self.git("rev-parse", "HEAD~1"), self.git("rev-parse", "HEAD")
        self.git("archive", "--prefix=deepseek-harness-"+self.tag+"/", "-o", "../src.tar.gz", "HEAD")
        Path("upstream/input").write_text("local edits\n")
        Path("patches").mkdir()
        self.files = [Path(n) for n in ("build.conf", "README.md", "README.en.md", "patches/README.md")]
        for f in self.files[1:]:
            f.write_text(self.old + ("（tag `dsh-v1.0.0`）" if f.parent.name == "patches" else " pnpm 11.1.0"))
        self.setup_patches([("old", "next"), ("next", "final")])
        self.enterContext(patch.object(update, "REPO", str(Path("local").resolve())))
        Path("local.git").symlink_to(Path("upstream").resolve())
        self.enterContext(patch.object(update, "download", lambda url, dest: dest.write_bytes(Path("src.tar.gz").read_bytes())))
        self.enterContext(redirect_stdout(StringIO()))

    def setup_patches(self, edits):
        sums = ["0"*64]
        names = []
        for i, (old, new) in enumerate(edits):
            file = Path(f"patches/{i:04}.patch")
            file.write_text(f"--- a/input\n+++ b/input\n@@ -1 +1 @@\n-{old}\n+{new}\n")
            names.append(f"'{file.name}'")
            sums.append(sha256(file.read_bytes()).hexdigest())
        self.files[0].write_text(f"pkgver=1.0.0\n_tag='dsh-v1.0.0'\n_commit='{self.old}'\n_pnpm_version='11.1.0'\n"
                                 + "source=(\n" + "\n".join(names) + ")\nsha256sums=("
                                 + " ".join(f"'{s}'" for s in sums) + ")\n")

    def snapshot(self):
        return [f.read_bytes() for f in self.files]

    def test_preview_and_update(self):
        initial = self.snapshot()
        update.update(self.tag, True)
        self.assertEqual(initial, self.snapshot())
        update.update(self.tag, False)
        config = self.files[0].read_text()
        self.assertIn("pkgver=1.1.0alpha2", config)
        self.assertIn(sha256(Path("src.tar.gz").read_bytes()).hexdigest(), config)
        self.assertIn("_pnpm_version='11.2.0'", config)
        for f in self.files:
            self.assertIn(self.new, f.read_text())
        self.assertEqual(Path("upstream/input").read_text(), "local edits\n")
        updated = self.snapshot()
        update.update(self.tag, False)
        self.assertEqual(updated, self.snapshot())

    def test_conflict_and_already_applied(self):
        self.setup_patches([("other", "old"), ("missing", "absent")])
        initial = self.snapshot()
        with self.assertRaises(ValueError) as error:
            update.update(self.tag, False)
        self.assertIn("0000.patch：可能已被上游吸收", str(error.exception))
        self.assertIn("0001.patch：冲突", str(error.exception))
        self.assertEqual(initial, self.snapshot())

    def test_wrong_archive_commit(self):
        initial = self.snapshot()
        with patch.object(update, "resolve", return_value=self.old), self.assertRaisesRegex(ValueError, "源码包"):
            update.update(self.tag, False)
        self.assertEqual(initial, self.snapshot())

    def test_reject_invalid_version(self):
        with self.assertRaisesRegex(ValueError, "非法上游"):
            update.update("dsh-v../foo", False)
