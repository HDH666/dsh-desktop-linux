#!/usr/bin/env bash
# 在原生 Linux ARM64 主机上生成 AppImage。
set -euo pipefail
[[ "$(uname -s)" == Linux && "$(uname -m)" == aarch64 ]] || { echo "需要 Linux ARM64" >&2; exit 1; }
[[ $# == 0 || ( $# == 1 && "$1" == --appimage ) ]] || { echo "仅支持 --appimage" >&2; exit 2; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/upstream"

# 目标架构跟本机走：交叉构建在 prepare 阶段就会失败（要执行目标平台的运行时）。
# shellcheck source=scripts/common.sh
source "$ROOT/scripts/common.sh" || exit 1
dsh_isolate_home || exit 1
ARCH="$(dsh_linux_arch)"
SCRIPT="package:linux:$ARCH:unsigned"

[[ -d "$UPSTREAM/apps/desktop" ]] || { echo "找不到 $UPSTREAM/apps/desktop，先跑 fetch-upstream.sh" >&2; exit 1; }

# --- pnpm 11（仓库要求 packageManager: pnpm@11.28.5）---
# 除了版本，还要求「它交给脚本的入口能被 node 执行」——理由与探法见 scripts/select-pnpm.sh。
# shellcheck source=scripts/select-pnpm.sh
source "$ROOT/scripts/select-pnpm.sh"

mkdir -p "$DSH_HOME"
"$PNPM" --dir "$UPSTREAM/apps/desktop" run "$SCRIPT"

# 保留上游打包时的内部命名，完成后统一对外文件名。
out="$UPSTREAM/apps/desktop/.desktop-build/targets/linux-arm64/unsigned-artifacts"
version="$(bash -c 'source "$1"; printf %s "${_tag#dsh-v}"' _ "$ROOT/build.conf")"
mv -T -- "$out/deepseek-harness-$version-linux-arm64-unsigned.AppImage" "$out/DSH-$version-arm64.AppImage"
