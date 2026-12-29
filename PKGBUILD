# ARM64 AppImage 构建清单。保留文件名以兼容读取版本和补丁列表的脚本。
# 构建使用官方 Git 检出，源码归档只供独立校验。
pkgname=dsh-desktop-linux
pkgver=0.4.1alpha1
pkgrel=1
_tag='dsh-v0.4.1-alpha.1'
_commit='c66d0951286d8351e85186dc50d660ae2703ba4c'
# GitHub 源码包的顶层目录名 = <repo>-<tag>，tag 自带的 "v" 不剥（实测 dsh-v0.2.1-alpha.2）
_srcdirname="deepseek-harness-$_tag"
_pnpm_version='11.28.5'


source=("$pkgname-$pkgver.tar.gz::https://github.com/deepseek-ai/deepseek-harness/archive/refs/tags/$_tag.tar.gz"
        # 按文件名顺序应用补丁
        '0001-desktop-target-model-add-linux-x64.patch'
        '0002-package-target-add-linux-x64.patch'
        '0003-electron-builder-linux-configuration.patch'
        '0004-prepare-target-electron-distribution.patch'
        '0006-desktop-package-linux-scripts.patch'
        '0007-tests-linux-x64-supported.patch'
        '0008-desktop-host-runtime-standalone-node.patch'
        '0009-desktop-packaging-host-runtime.patch'
        '0017-desktop-host-resources-path.patch'
        '0021-linux-omit-cli.patch'
        '0023-kylin-xwayland.patch')
sha256sums=('3379e70bfe75a80e1bce0a9b346d258f8f8c5bb63393dae81f680171e08fa993'
            'cd64cc309604a43ea8e6738eff7edf020e2ab6733b19d3853a1bfcf61cf31f6e'
            '29b0713c0f45c5091f71aae29382c2dd2d24352034fe0b515c6c417a278724b1'
            'b0fdeb8ad68f32defe0d302356aa84eb0603ee27d022d95d51daf22f9483f455'
            'dc55492362fa9cb5e213f2d636e72dfca578a688402ed375e565ff3afd5cde43'
            '941dda1bd25f06377c03eec363e64c8970161520838f3a181fbcc1c84c39bcd9'
            '3f4ac89bd73483db043906d8b8ef714388c00db7bf57ff595ec39378d5018fa0'
            '33280e14a4c27dc208b8515018e0448a3115721e9e1b13e6ffc0d6602b606c59'
            '6722b328e454a0086b53e8e9dca66ef4ed322139226536ed744f7cffd9a80465'
            'c81b6936602529e061d05c8f602f78365c8cb301c83d9385636e20d2301395b9'
            '0ddb52d7b4c2e159ea7f53c4363a7cfac75204cc8a8b1670f08f1046bffbedba'
            'a0c897a5515127280f71f542d33cb9689a05d1a3dceacce2fc722bf715b654a3')

# 这两段函数也供 scripts/select-pnpm.sh 调用，探测 pnpm 的实际执行方式。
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
