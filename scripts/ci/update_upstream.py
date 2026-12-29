"""预检官方 tag 和补丁，成功后才更新构建清单与版本文档。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

from pnpm import upstream_pnpm
from release import pkgver_from_tag

REPO = "https://github.com/deepseek-ai/deepseek-harness"


def resolve(tag):
    ref = "refs/tags/" + tag
    output = subprocess.check_output(
        ["git", "ls-remote", "--exit-code", REPO + ".git", ref, ref + "^{}"], text=True)
    refs = {name: sha for sha, name in map(str.split, output.splitlines())}
    sha = refs.get(ref + "^{}", refs[ref])
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("上游提交格式错误")
    return sha


def download(url, path):
    subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "300", "-o", path, url], check=True)


def unpack(archive, tag, sha):
    if not hasattr(tarfile, "data_filter"):
        raise ValueError("需要支持 tarfile.data_filter 的 Python，建议使用 Python 3.12+")
    with tarfile.open(archive) as tar:
        if tar.pax_headers.get("comment") != sha or tar.next().name != "deepseek-harness-" + tag:
            raise ValueError("源码包与官方 tag 的提交或目录名不一致")
        tar.extractall(archive.parent, filter="data")
    return archive.parent / ("deepseek-harness-" + tag)


def versions(root):
    data = json.loads((root / "package.json").read_text())
    desktop = json.loads((root / "apps/desktop/package.json").read_text())
    return {"Node": data["engines"]["node"], "pnpm": upstream_pnpm(root / "package.json"),
            "Electron": desktop["devDependencies"]["electron"]}


def previous(tmp, sha):
    # 从固定提交读取，避免使用本地已经打补丁的工作树。
    for name in ("package.json", "apps/desktop/package.json"):
        path = tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(["git", "-C", "upstream", "show", f"{sha}:{name}"], capture_output=True)
        if result.returncode == 0:
            path.write_bytes(result.stdout)
        else:
            download(f"https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/{sha}/{name}", path)
    return versions(tmp)


def trial(root, patches):
    failed = []
    for patch in patches:
        cmd = ["git", "apply", "--whitespace=nowarn"]
        result = subprocess.run([*cmd, patch.resolve()], cwd=root, capture_output=True, text=True)
        if result.returncode == 0:
            print("通过", patch.name)
            continue
        reverse = subprocess.run([*cmd, "--reverse", "--check", patch.resolve()], cwd=root, capture_output=True)
        reason = "可能已被上游吸收，请人工复核" if reverse.returncode == 0 else "冲突或前置补丁缺失"
        failed.append(f"{patch.name}：{reason}\n{result.stderr.strip()}")
    if failed:
        raise ValueError("\n".join(failed))


def replace_one(text, pattern, value):
    result, count = re.subn(pattern, lambda _: value, text, flags=re.M)
    if count != 1:
        raise ValueError(f"预期唯一匹配，实际 {count} 处：{pattern}")
    return result


def update(tag, dry_run):
    version = pkgver_from_tag(tag)
    manifest = Path("build.conf")
    config = manifest.read_text()
    fields = dict(re.findall(r"^(_\w+)='([^']+)'$", config, re.M))
    old, old_sha = fields["_tag"], fields["_commit"]
    sha = resolve(tag)
    if old == tag and old_sha != sha:
        raise ValueError("已锁定的同名 tag 移动了，请人工核对")
    print(f"{old} → {tag} ({sha})", flush=True)
    patches = sorted(Path("patches").glob("*.patch"))
    if not patches or [p.name for p in patches] != re.findall(r"^\s*'([^']+\.patch)'", config, re.M):
        raise ValueError("补丁列表与清单不一致，请先核对补丁编号")
    pinned = re.findall(r"'([0-9a-f]{64})'", config)
    if len(pinned) != len(patches) + 1 or pinned[1:] != [hashlib.sha256(p.read_bytes()).hexdigest() for p in patches]:
        raise ValueError("补丁摘要不匹配，请先审查本地修改并同步清单")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.tar.gz"
        download(f"{REPO}/archive/refs/tags/{tag}.tar.gz", archive)
        root = unpack(archive, tag, sha)
        with archive.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if old == tag and pinned[0] != digest:
            raise ValueError("同版本源码包摘要变化，请人工核对")
        after = versions(root)
        before = after if sha == old_sha else previous(Path(tmp) / "old", old_sha)
        for key, value in after.items():
            print(f"{key}: {before[key]} → {value}" if before[key] != value else f"{key}: {value}（不变）")
        trial(root, patches)
    new = replace_one(config, r"^pkgver=.*$", f"pkgver={version}")
    for key, value in [("_tag", tag), ("_commit", sha), ("_pnpm_version", after["pnpm"])]:
        new = replace_one(new, f"^{key}=.*$", f"{key}='{value}'")
    new = replace_one(new, r"^sha256sums=\('[a-f0-9]{64}'", f"sha256sums=('{digest}'")
    changes = {manifest: new}
    for name in ["README.md", "README.en.md", "patches/README.md"]:
        text = replace_one(Path(name).read_text(), old_sha, sha)
        if name.startswith("patches/"):
            text = replace_one(text, re.escape(f"（tag `{old}`）"), f"（tag `{tag}`）")
        else:
            text = replace_one(text, re.escape("pnpm " + fields["_pnpm_version"]), "pnpm " + after["pnpm"])
        changes[Path(name)] = text
    for path, content in changes.items():
        if path.read_text() != content:
            print("将更新" if dry_run else "更新", path)
            if not dry_run:
                path.write_text(content)
    print(f"源码 SHA256 {digest}")
    if before["Node"] != after["Node"]:
        print("请复核 .github/workflows/build.yml 的 NODE_VERSION 和双语构建说明")
    if before["Electron"] != after["Electron"]:
        print("请复核 Electron 补丁、原生模块和窗口启动行为")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="例如 0.4.1-alpha.1 或 dsh-v0.4.1-alpha.1")
    parser.add_argument("--dry-run", action="store_true", help="只检查，不写文件")
    args = parser.parse_args()
    try:
        update("dsh-v" + args.version.removeprefix("dsh-v"), args.dry_run)
    except (ValueError, OSError, KeyError, tarfile.TarError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"升级中止：{error}\n")
