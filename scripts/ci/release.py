"""锁定版本的格式检查。"""
import re

BASE = r"[0-9]+\.[0-9]+\.[0-9]+"
STAGE = r"alpha|beta|rc"
PKGREL = r"[1-9][0-9]*"


def pkgver_from_tag(tag):
    match = re.fullmatch(rf"dsh-v({BASE})(?:-({STAGE})\.([0-9]+))?", tag)
    if not match:
        raise ValueError(f"非法上游 tag：{tag!r}")
    return "".join(match.groups(default=""))
