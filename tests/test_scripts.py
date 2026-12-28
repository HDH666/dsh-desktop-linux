"""离线回归测试。只在临时目录里运行脚本副本，不需要下载上游或安装应用。"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ScriptTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.upstream = self.root / "upstream"
        shutil.copytree(ROOT / "scripts", self.root / "scripts")
        for name in ("PKGBUILD", "patches"):
            (self.root / name).symlink_to(ROOT / name)

    def call(self, *args, success=True, **env):
        result = subprocess.run(args, cwd=self.root, text=True, timeout=30,
                                env={**os.environ, "HOME": str(self.root), **env},
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode == 0, success, result.stdout)
        return result.stdout

    def test_home(self):
        real = self.root / ".dsh"
        real.mkdir()
        (self.root / "alias").symlink_to(real)
        command = ['bash', '-c', 'source scripts/common.sh && dsh_isolate_home && echo "$DSH_HOME"']
        for path in ["", "   ", "~/.dsh", "~\\.dsh", str(real) + "/", "./alias/subdir", "a/../.dsh"]:
            with self.subTest(path=path):
                self.call(*command, success=False, DSH_DESKTOP_LINUX_HOME=path)
        output = self.call(*command, DSH_HOME=str(real), DSH_DESKTOP_LINUX_HOME="test dir")
        self.assertEqual(output.strip(), str(self.root / "test dir"))
        self.call(*command, success=False, HOME="")
        self.call("env", "-u", "HOME", *command, success=False)
        self.call(*command, NODE_OPTIONS="--invalid-option", DSH_DESKTOP_LINUX_HOME="isolated")

    def test_check_patches_in_order(self):
        self.call("git", "init", "-q", self.upstream)
        def git(*args):
            return self.call("git", "-C", self.upstream, *args)

        target = self.upstream / "file"
        target.write_text("base\n")
        git("add", "file")
        git("-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "base")
        patches = self.root / "patches"
        patches.unlink()
        patches.mkdir()
        for i, (old, new) in enumerate([("base", "first"), ("first", "second")]):
            (patches / f"{i}.patch").write_text(f"--- a/file\n+++ b/file\n@@ -1 +1 @@\n-{old}\n+{new}\n")
        target.write_text("staged\n")
        git("add", "file")
        target.write_text("local\n")
        objects = self.upstream / ".git/objects"
        before = set(objects.rglob("*"))
        self.call("scripts/apply-patches.sh", "--check")
        (patches / "0.patch").unlink()
        self.call("scripts/apply-patches.sh", "--check", success=False)
        self.assertEqual(set(objects.rglob("*")), before)
        self.assertEqual(git("show", ":file"), "staged\n")
        self.assertEqual(target.read_text(), "local\n")

    def stub(self, name, body):
        path = self.root / name
        path.write_text("#!/bin/bash\n" + body + "\n")
        path.chmod(0o755)
        return path

    def test_smoke_fatal_dialog(self):
        app = self.stub("app", "exec /bin/sleep 20")
        self.stub("Xvfb", "exec /bin/sleep 20")
        self.stub("sleep", "exec /bin/sleep 0.05")
        self.stub("xdotool", """[[ "$*" == *"--all"* && "${!#}" == '%@' ]] || exit 1
echo Main
if [[ -e "$SMOKE_OUT/seen" ]]; then echo 'DeepSeek Harness 无法使用'; fi
touch "$SMOKE_OUT/seen" """)
        self.stub("import", 'touch "$3"')
        output = self.call("scripts/smoke-display.sh", app, "test", success=False,
                           SMOKE_OUT=str(self.root), PATH=f"{self.root}:{os.environ['PATH']}")
        self.assertIn("应用弹出了启动失败对话框", output)
        self.assertTrue((self.root / "startup-test.png").is_file())

    def test_large_readelf(self):
        directory = self.root / "elf"
        directory.mkdir()
        (directory / "node").write_bytes(b"\x7fELF\x02\x01" + bytes(12) + b"\x3e\x00")
        self.stub("readelf", "head -c 1200000 /dev/zero; echo ' GLIBC_2.31'")
        result = self.call("node", "scripts/verify-elf.mjs", directory, "x64",
                           PATH=f"{self.root}:{os.environ['PATH']}")
        self.assertIn("最高 GLIBC 2.31", result)

    def test_fetch(self):
        remote = self.root / "repo"
        self.call("git", "init", "-q", "-b", "main", remote)
        self.call("git", "-C", remote, "-c", "user.name=test", "-c", "user.email=test@example.org",
                  "commit", "--allow-empty", "-qm", "fixture")
        env = dict(REPO_URL=remote.as_uri(), REFRESH="1")
        self.upstream.mkdir()
        sentinel = self.upstream / "keep"
        sentinel.touch()
        self.call("scripts/fetch-upstream.sh", "main", success=False, **env)
        self.assertTrue(sentinel.is_file())
        sentinel.unlink()
        self.call("scripts/fetch-upstream.sh", "main", **env)
        sentinel.touch()
        self.call("scripts/fetch-upstream.sh", "missing", success=False, **env)
        self.assertTrue(sentinel.is_file())
        self.call("scripts/fetch-upstream.sh", "--commit", "0" * 40, "main", success=False, **env)
        self.assertTrue(sentinel.is_file())
        self.call("scripts/fetch-upstream.sh", "main", **env)
        self.assertFalse(sentinel.exists())

    def test_verify_modes(self):
        out = self.upstream / "apps/desktop/.desktop-build/targets/linux-arm64/unsigned-artifacts"
        out.mkdir(parents=True)
        version = self.call("bash", "-c", 'source PKGBUILD && echo "${_tag#dsh-v}"').strip()
        image = out / f"deepseek-harness-{version}-linux-arm64-unsigned.AppImage"
        def verify():
            return self.call("scripts/verify.sh", success=False)
        self.assertIn("只应生成一个", verify())
        image.touch()
        self.assertIn("必须是非空普通文件", verify())
        image.unlink()
        image.symlink_to(ROOT / "PKGBUILD")
        self.assertIn("必须是非空普通文件", verify())
        for name in ("other.AppImage", "other.rpm", "other.deb"):
            extra = out / name
            extra.touch()
            self.assertIn("只应生成一个", verify())
            extra.unlink()
        image.unlink()
        (out / image.name.replace("arm64", "x86_64")).touch()
        self.assertIn("只应生成一个", verify())
        result = self.call("scripts/verify.sh", "--dir", success=False)
        self.assertNotIn("只应生成一个", result)
        self.call("scripts/verify.sh", "--all", success=False)

    def test_build_rejects_other_targets(self):
        self.stub("uname", 'if [[ "$1" == -s ]]; then echo Linux; else echo "$MACHINE"; fi')
        path = f"{self.root}:{os.environ['PATH']}"
        for mode in ("--deb", "--rpm", "--all", "--dir"):
            output = self.call("scripts/build.sh", mode, success=False, PATH=path, MACHINE="aarch64")
            self.assertIn("仅支持 --appimage", output)
        output = self.call("scripts/build.sh", success=False, PATH=path, MACHINE="x86_64")
        self.assertIn("需要 Linux ARM64", output)


if __name__ == "__main__":
    unittest.main()
