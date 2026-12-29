"""仅检查下载的构建产物，绝不执行其中的文件或命令。"""
import hashlib
from pathlib import Path
import re
import sys

from release import pkgver_from_tag


def check(folder, tree):
    tag = re.search(r"^_tag='([^']+)'$", Path("build.conf").read_text(), re.M)
    if not tag:
        raise ValueError("缺少官方版本")
    pkgver_from_tag(tag[1])
    version = tag[1].removeprefix("dsh-v")
    image = folder / f"DSH-{version}-arm64.AppImage"
    files = {image, folder / "SHA256SUMS", folder / "BUILD_TREE"}
    if set(folder.iterdir()) != files or any(f.is_symlink() or not f.is_file() for f in files):
        raise ValueError("构建产物的名称或文件类型不匹配")
    if (folder / "BUILD_TREE").read_text().strip() != tree:
        raise ValueError("安装包对应代码树与 master 不一致")
    if not image.stat().st_size:
        raise ValueError("空安装包")
    with image.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if (folder / "SHA256SUMS").read_text() != f"{digest}  {image.name}\n":
        raise ValueError("安装包 SHA256 或文件名不匹配")
    return version


if __name__ == "__main__":
    print("VERSION=" + check(Path(sys.argv[1]), sys.argv[2]))
