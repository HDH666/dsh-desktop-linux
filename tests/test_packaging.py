"""离线测试 CI 的版本、文件名、摘要规则和两条构建路径的 pnpm 选择。"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD = ["python3", "-B", ROOT / "scripts/ci/build.py"]


class PackagingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, HOME=tmp.name, GITHUB_EVENT_NAME="workflow_dispatch", INPUT_REF="")
        (self.root / "PKGBUILD").write_text(
            "pkgname=dsh-desktop-linux\npkgver=1.2.3rc4\npkgrel=2\n"
            "_tag=dsh-v1.2.3-rc.4\n_commit=" + "a" * 40 + "\n_pnpm_version=11.2.3\n"
        )

    def call(self, *args, success=True, **env):
        result = subprocess.run(args, cwd=self.root, env={**self.env, **env}, timeout=20,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stderr + result.stdout)
        return result.stdout

    def test_pnpm_pin(self):
        metadata = self.root / "pkg.nul"
        manifest = self.root / "package.json"
        manifest.write_text('{"packageManager":"pnpm@11.2.3"}')
        command = ["python3", "-B", ROOT / "scripts/check_static.py", "pnpm", metadata, manifest]
        for version in ("", "latest", "11.2", "11.2.3.", "11.2.4"):
            with self.subTest(version=version):
                metadata.write_bytes(f"_pnpm_version\t{version}\0".encode())
                self.call(*command, success=False)
        metadata.write_bytes(b"_pnpm_version\t11.2.3\0")
        self.assertIn("pnpm@11.2.3", self.call(*command))
        manifest.write_text('{"packageManager":"npm@11.2.3"}')
        self.call(*command, success=False)

    def test_only_arm64_appimage(self):
        import yaml

        workflow = yaml.safe_load((ROOT / ".github/workflows/build.yml").read_text())
        self.assertEqual(set(workflow["jobs"]), {"check", "package"})
        job = workflow["jobs"]["package"]
        self.assertTrue(job["runs-on"].endswith("-arm"))
        self.assertNotIn("strategy", job)
        steps = job["steps"]
        build, = [s for s in steps if "scripts/build.sh" in s.get("run", "")]
        self.assertEqual(build["run"], "./scripts/build.sh --appimage")
        upload, = [s for s in steps if s.get("uses", "").startswith("actions/upload-artifact@")]
        self.assertEqual(upload["with"]["path"].splitlines(), [
            "${{ env.OUT }}/*.AppImage", "${{ env.OUT }}/SHA256SUMS", "${{ env.OUT }}/BUILD_TREE",
        ])
        self.assertEqual(upload["with"]["if-no-files-found"], "error")
        self.assertIn("linux-arm64/unsigned-artifacts", workflow["env"]["OUT"])
        self.assertTrue(any("smoke-appimage.sh" in s.get("run", "") for s in steps[:steps.index(upload)]))

    def test_workflow_triggers(self):
        import yaml
        workflows = ROOT / ".github/workflows"
        build, release = [yaml.load((workflows / f"{name}.yml").read_text(), Loader=yaml.BaseLoader)
                          for name in ("build", "release")]
        self.assertEqual(set(build["on"]), {"pull_request", "workflow_dispatch"})
        self.assertEqual(build["jobs"]["package"]["needs"], "check")
        self.assertEqual(set(release["on"]), {"workflow_dispatch"})
        self.assertEqual(release["on"]["workflow_dispatch"]["inputs"]["publish"]["default"], "false")
        steps = release["jobs"]["release"]["steps"]
        self.assertFalse(any("scripts/build.sh" in step.get("run", "") for step in steps))
        self.assertEqual(steps[-1]["if"], "inputs.publish")

    def test_release_requires_matching_tree_filename_and_digest(self):
        import hashlib
        folder = self.root / "dist"
        folder.mkdir()
        (self.root / "PKGBUILD").write_text("_tag='dsh-v1.2.3-rc.4'\n")
        image = folder / "DSH-1.2.3-rc.4-arm64.AppImage"
        image.write_bytes(b"test")
        tree = "a" * 40
        (folder / "BUILD_TREE").write_text(tree + "\n")
        (folder / "SHA256SUMS").write_text(hashlib.sha256(b"test").hexdigest() + "  " + image.name + "\n")
        check = ["python3", ROOT / "scripts/ci/check_release.py", folder]
        self.assertEqual(self.call(*check, tree).strip(), "VERSION=1.2.3-rc.4")
        self.call(*check, "b" * 40, success=False)
        image.write_bytes(b"changed")
        self.call(*check, tree, success=False)
        image.rename(folder / "wrong.AppImage")
        self.call(*check, tree, success=False)

    def test_ui_metric_streams(self):
        # 用两次采样代替真实轮询。失败时即使 stdout 仍有合法值，也不能判通过。
        probe = r"""
source "$1"
seq() { echo '1 2'; }
sleep() { :; }
ok() { echo "PASS $1"; }
bad() { echo "FAIL $1"; }
ui_metric() {
    if [[ "$2" == nodes ]]; then echo 123; else echo true; fi
    if [[ "$MODE" == error ]]; then
        echo "probe failed: $2" >&2
        return 3
    fi
    echo 'Node warning' >&2
}
verify_ui 0 "$PWD/ui.err"
"""
        command = ["bash", "-uc", probe, "_", ROOT / "scripts/verify-desktop.sh"]
        output = self.call(*command, MODE="warning")
        self.assertEqual(output.count("PASS "), 3, output)
        self.assertNotIn("Node warning", output)
        output = self.call(*command, MODE="error")
        self.assertEqual(output.count("FAIL "), 3, output)
        for metric in ("nodes", "controls", "menu"):
            self.assertIn(f"probe failed: {metric}", output)

    def test_ui_diagnostic(self):
        # 拦截本进程内的 fetch，不需要浏览器或监听端口。
        fixture = self.root / "probe.mjs"
        fixture.write_text("""
globalThis.fetch = async () => ({
  json: async () => [{ type: 'page', url: 'dsh-app://app-other/failed?token=private#fragment' }],
})
await import(process.argv[4])
""")
        result = subprocess.run(["node", fixture, "0", "nodes", ROOT / "scripts/verify-ui.mjs"],
                                cwd=self.root, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("dsh-app://app-other/failed", result.stderr)
        self.assertNotIn("private", result.stderr)
        self.assertNotIn("fragment", result.stderr)

    def test_pnpm(self):
        (self.root / "upstream").mkdir()
        (self.root / "upstream/package.json").write_text('{"packageManager":"pnpm@11.5.0"}')
        self.assertEqual(self.call(*BUILD, "pnpm").strip(), "11.5.0")
        fallback = self.root / ".local/share/dsh-pnpm-11/node_modules/.bin/pnpm"
        system = self.root / "bin/pnpm"
        for path, code in [(system, 1), (fallback, 0)]:
            path.parent.mkdir(parents=True)
            path.write_text('#!/bin/bash\nif [[ "$1" == --version ]]; then echo 11.7.0; exit 0; fi\n'
                            '[[ "$*" == "run --silent probe" && -s probe.cjs ]] || exit 2\n'
                            f'exit {code}\n')
            path.chmod(0o755)
        self.env["PATH"] = f"{system.parent}:{os.environ['PATH']}"
        shutil.copy2(ROOT / "PKGBUILD", self.root)
        for command in ('source "$1"; echo "$PNPM"', 'source ./PKGBUILD; _dsh_select_pnpm'):
            output = self.call("bash", "-euc", command, "_", ROOT / "scripts/select-pnpm.sh")
            self.assertEqual(output.strip(), str(fallback))
        fallback.unlink()
        self.call("bash", "-ec", 'source "$1"', "_", ROOT / "scripts/select-pnpm.sh", success=False)


if __name__ == "__main__":
    unittest.main()
