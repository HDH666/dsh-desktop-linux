"""用实际生成的 AppRun 和临时替身检查 Electron 收到的完整参数。"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(launcher):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        script = root / "AppRun"
        script.write_text(launcher.replace("/etc/os-release", '"$APPDIR/os-release"'))
        for name, action in {
            "deepseek-harness": 'printf "%s\\0" "$@"',
            "unshare": "exit 0",
            "uname": 'echo "$TEST_ARCH"',
        }.items():
            path = root / name
            path.write_text("#!/bin/sh\n" + action + "\n")
            path.chmod(0o755)
        env = dict(os.environ, APPDIR=tmp, APPIMAGE_EXIT_AFTER_INSTALL="",
                   PATH=tmp + ":" + os.environ["PATH"], TEST_ARCH="aarch64",
                   XDG_SESSION_TYPE="wayland", DISPLAY=":0")
        x11 = "--ozone-platform=x11"
        extra = ["--force-device-scale-factor=1.5", "file with spaces", "dsh://open"]
        for distro, overrides, args, expected in [
            ("kylin", {}, [], [x11]),
            ('"kylin"', {}, extra, [x11, *extra]),
            ("kylin", {}, [x11], [x11]),
            ("kylin", {}, ["--ozone-platform=wayland"], ["--ozone-platform=wayland"]),
            ("kylin", {"DISPLAY": ""}, [], []),
            ("kylin", {"XDG_SESSION_TYPE": "x11"}, [], []),
            ("kylin", {"TEST_ARCH": "x86_64"}, [], []),
            ("ubuntu", {}, extra, extra),
        ]:
            (root / "os-release").write_text(f"ID={distro}\n")
            out = subprocess.check_output(["bash", str(script), *args], env={**env, **overrides})
            actual = out.decode().rstrip("\0").split("\0") if out.strip(b"\0") else []
            if actual != expected:
                raise AssertionError((distro, overrides, args, expected, actual))
        print("AppRun 参数测试通过（8 项）")


if __name__ == "__main__":
    check(Path(sys.argv[1]).read_text())
