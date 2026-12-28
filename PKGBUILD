# ARM64 AppImage 构建清单。保留文件名以兼容读取版本和补丁列表的脚本。
# 构建使用官方 Git 检出，源码归档只供独立校验。
pkgname=dsh-desktop-linux
pkgver=0.4.0rc1
pkgrel=1
_tag='dsh-v0.4.0-rc.1'
_commit='a27af8b2726eccfcbdbffc1c79b5100248bb81bc'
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
        '0013-desktop-linux-tray.patch'
        '0017-desktop-host-resources-path.patch'
        '0021-linux-omit-cli.patch'
        'tray-linux.png')
sha256sums=('062899cf60aaff507f2ad96eabfe7366598d35a40a3f689560c45a2d03ac70ae'
            'cd64cc309604a43ea8e6738eff7edf020e2ab6733b19d3853a1bfcf61cf31f6e'
            '29b0713c0f45c5091f71aae29382c2dd2d24352034fe0b515c6c417a278724b1'
            '25248289e5fa1e14ff75aea663517459aba159f898b78b753193a7a5b1443e05'
            '9d6f4b0c701d68ff350cbe97ae7ca1b9c723338417ac813ec90b0fb014c95968'
            '6aadd274024cedee4b48824351a91601f756f002fca2ce682207609aebe1c67d'
            '3f4ac89bd73483db043906d8b8ef714388c00db7bf57ff595ec39378d5018fa0'
            'c0ebcff445713bd091bd0d60cf1cb727958c8e1f5fc09325aec48683a3f5c0f4'
            '8331ff3252a8a41f0785a9d2a88b14a64d20c63b44c9c9d7fbbaaf5157159976'
            '1eb2d91810338e344b61c7f10d4ff00222a3c2f67793bd7da924ef4cc423616c'
            'd8fbc38fab08edb10f97fe5ea98562013036f6493c5a7e18eaa608428042b388'
            '0ddb52d7b4c2e159ea7f53c4363a7cfac75204cc8a8b1670f08f1046bffbedba'
            'd1153ab7bb1c61ca7f6568b4525f6c3f3c7bf9a9e29af1697f3c02da7dee5322')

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
