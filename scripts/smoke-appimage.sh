#!/usr/bin/env bash
# 在虚拟显示器上真的启动一次打包好的 AppImage，确认它能开出窗口。
#
#   ./scripts/smoke-appimage.sh <目录> [架构标签]
#
# 解包后检查 AppRun 参数，再用 smoke-display.sh 验证窗口启动。
set -uo pipefail

DIR="${1:-}"
LABEL="${2:-$(uname -m)}"
if [[ -z "$DIR" ]]; then
  echo "用法：$0 <AppImage 所在目录> [架构标签]" >&2
  exit 2
fi

for tool in Xvfb xdotool; do
  command -v "$tool" >/dev/null 2>&1 || { echo "缺少 $tool（CI 的依赖安装步骤应该先装好）" >&2; exit 2; }
done

shopt -s nullglob
images=("$DIR"/*.AppImage)
if (( ${#images[@]} != 1 )); then
  echo "失败：$DIR 里应当正好有一个 .AppImage，实际 ${#images[@]} 个" >&2
  exit 1
fi
image="$(cd "$(dirname "${images[0]}")" && pwd)/$(basename "${images[0]}")"

work="$(mktemp -d /tmp/dsh-smoke-XXXXXX)" || exit 1
trap 'rm -rf "$work"' EXIT

echo "== 目标：$image（$LABEL，$(stat -Lc %s "$image") 字节）=="
echo "== 解包 =="
# FUSE 挂载已由 test-mounted.sh 单独验证。
if ! ( cd "$work" && "$image" --appimage-extract ) >"$work/extract.log" 2>&1; then
  echo "失败：AppImage 解包失败" >&2
  sed -n '1,40p' "$work/extract.log" >&2
  exit 1
fi
appdir="$work/squashfs-root"
if [[ ! -x "$appdir/AppRun" ]]; then
  echo "失败：解包后没有可执行的 AppRun" >&2
  sed -n '1,40p' "$work/extract.log" >&2
  exit 1
fi

python3 "$(dirname "${BASH_SOURCE[0]}")/test-apprun.py" "$appdir/AppRun" || exit 1
bash "$(dirname "${BASH_SOURCE[0]}")/smoke-display.sh" "$appdir/AppRun" "$LABEL" --cwd "$appdir"
