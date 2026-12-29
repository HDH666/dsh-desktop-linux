# shellcheck shell=bash
# 仅在子 shell 中加载清单和探测函数。
PNPM="$(
  # shellcheck source=build.conf
  source "$(dirname "${BASH_SOURCE[0]}")/../build.conf" || exit 1
# 上游 package-target.ts、flock-entry.ts 和 dev.ts 会直接用 node 执行 npm_execpath。
# pnpm 自管理可能切到 @pnpm/exe 二进制，需要在相同的 packageManager 下实测入口。
_dsh_pnpm_entry_runs_under_node() (
  local probe
  probe="$(mktemp -d)" || return 1
  trap 'rm -rf -- "$probe"' EXIT
  cd "$probe" || return 1
  cat > package.json <<JSON
{ "name": "pnpm-entry-probe", "private": true, "packageManager": "pnpm@$_pnpm_version",
  "scripts": { "probe": "node probe.cjs" } }
JSON
  cat > probe.cjs <<'JS'
require('node:child_process').execFileSync(process.execPath, [process.env.npm_execpath, '--version'], { stdio: 'ignore' })
JS
  "$1" run --silent probe >/dev/null 2>&1
)

# stdout 只返回被选中的可执行路径，诊断信息走 stderr。
_dsh_select_pnpm() {
  local system fallback candidate version
  system="$(command -v pnpm || true)"
  fallback="$HOME/.local/share/dsh-pnpm-11/node_modules/.bin/pnpm"
  for candidate in "$system" "$fallback"; do
    [[ -x "$candidate" ]] || continue
    version="$("$candidate" --version 2>/dev/null)" || continue
    if [[ "$version" != "${_pnpm_version%%.*}."* ]]; then
      echo "跳过 $candidate：版本 $version 与 pnpm@$_pnpm_version 主版本不符" >&2
    elif ! _dsh_pnpm_entry_runs_under_node "$candidate"; then
      echo "跳过 $candidate：npm_execpath 无法由 node 执行，请用 npm 或 corepack 安装" >&2
    else
      echo "==> 使用 $candidate ($version)" >&2
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  echo "请安装隔离版 pnpm：npm i --prefix ~/.local/share/dsh-pnpm-11 pnpm@$_pnpm_version" >&2
  return 1
}
_dsh_select_pnpm
)" || exit 1
[[ -x "$PNPM" ]] || { echo "找不到可执行的 pnpm" >&2; exit 1; }
