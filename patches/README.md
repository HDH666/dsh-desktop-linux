# 补丁

按文件名顺序应用（见 `scripts/apply-patches.sh`），全部相对上游 `a27af8b2726eccfcbdbffc1c79b5100248bb81bc`（tag `dsh-v0.4.0-rc.1`）。

组织约定：**一条改动只属于一个补丁**。每个补丁都是相对同一个基线的独立 diff，改动互不重复、
按编号应用（顺序依赖见下）。补丁由 `git diff -- <files>` 从开发工作树生成；**一个文件可以被
多个补丁触及**，此时必须按「基线 + 只有这一个补丁」的隔离树取 diff，否则会把另一个补丁的
hunk 一起带进来。

**0017 依赖 0008，必须按顺序应用。**

`0017` 的 5 个文件（`src/node-environment.ts`、`src/main.ts`、`tests/host-process.spec.ts`、
`tests/node-environment.spec.ts`、`desktop-host/src/index.ts`）全部也属于 `0008`，而且它的 diff 上下文含
`0008` 新增的行（`resourcesPath?: string` 紧挨着 `0008` 加的 `readonly electron: boolean`），所以它单独
打在干净基线上会直接 reject，只有排在 `0008` 之后才成立 —— 现有系列靠「按文件名顺序」恰好满足。
重生这类补丁要走两阶段：先在「新基线 + 前置补丁」上重算，再叠它自己的增量。

**编号 `0014` 已作废，空号不复用。** 它当年把 lockfile 里 electron 的解析从 44.0.0 提到 44.4.5
（那个版本的 Linux 托盘在 KDE 与 GNOME 下都注册不上）；0.2.1-alpha.2 的 lockfile 自己解析到 44.7.0，
上游的 `^44.7.0` 也已经不允许 44.4.5 —— 留着不只是多余，还会让 `pnpm install --frozen-lockfile`
直接失败。所以删掉它，`0015` 的编号保持不动：已推送的历史（`e8a3fcd` 的标题与正文）里
点名的就是 `0015`，重编号只会让发布出去的文字与工作树对不上。

**编号 `0015` 也已作废（自 0.2.2-alpha.2 起），同样不复用。** 它原本给关窗提示浮层在 Wayland 下补一次
`did-finish-load` 的 reveal：那时浮层是独立的 `transparent: true` + `show: false` 窗口，只在
`ready-to-show` 里 `show()`，而 Wayland 下这种窗口不报首帧，浮层建好了却 `isVisible() === false`。
0.2.2-alpha.2 把浮层换成挂在主窗口上的 `WebContentsView`（`setBackgroundColor('#00000000')` +
`contentView.addChildView`），既没有窗口也没有 `show()` / `ready-to-show`，补丁对新结构是零改动，
所以整条移除。

## 让 Linux 成为受支持的 target（0001–0007）

| 补丁 | 覆盖文件 | 内容 |
|---|---|---|
| `0001-desktop-target-model-add-linux-x64.patch` | `desktop-build-paths.{mjs,d.mts}`、`apps/desktop-publisher/src/desktop-auto-update-environment.{mjs,d.mts}`、`apps/desktop-publisher/src/desktop-publish-targets.ts`、`apps/desktop/scripts/desktop-publication-summary.ts`、`retain-desktop-ci.ts` | 上游 0.3.0 已原生支持 `linux-x64`；本补丁只补 `linux-arm64`：target 白名单/联合类型、publisher 的 payload 文件名与发布资格、publication summary 的安装包后缀，以及 `retain-desktop-ci.ts` 中 `route.target` 与保留清单 `target` 的类型收窄（`linux-arm64` 是本地构建目标，不走上游发布路由）。不再新增 `desktopElectronExecutablePath()`——上游的 `preparedElectronExecutable()` 已覆盖 Linux |
| `0002-package-target-add-linux-x64.patch` | `package-target.ts`、`desktop-upload-plan.ts` | 打包目标表与上传计划只补 `linux-arm64`；宿主守卫改为「宿主架构 == 目标架构」（上游的 Linux 守卫写死 x64；交叉构建在 prepare 阶段即需执行目标平台的 Electron / Node / Python，必须原生构建） |
| `0003-electron-builder-linux-configuration.patch` | `electron-builder-config.mjs`、`electron-builder.config.d.mts`、`tests/installer-packaging.spec.ts` | 上游 0.3.0 的 Linux 块只到 AppImage（`executableName`、`executableArgs`、`icon-windows.png`、`category`、`toolsets.appimage`）；本补丁补 deb/rpm 目标与 `packageName`/`packageCategory`/`depends`、`linux.synopsis`、maintainer/homepage、`DSH_DESKTOP_TARGET_FORMATS` 选择器、`syncDesktopName`、SVG 图标（单个 PNG 会被原样装进 `hicolor/1024x1024/apps`，部分发行版不声明该目录；SVG 落到 `hicolor/scalable/apps`）、Linux 关 asar，并把 `executableArgs: []` 移到 `appImage` 作用域（避免 fpm 的 Exec 行多一个空格）；单测对着 `FpmTarget.getDefaultDepends()` 核依赖数组 |
| `0004-prepare-target-electron-distribution.patch` | `prepare-dsh.ts`、`prepare-runtime.ts`、`runtime-file-policy.ts`、`tests/runtime-file-policy.spec.ts` | 上游已在 `prepare-runtime` 里按目标平台准备 Electron 并让 `prepareCli` 支持 Linux；本补丁把 Host 运行时（`desktopNodeRuntime`）接进 `prepare-dsh` 的打包期 pnpm/冒烟与 `prepare-runtime` 的 `versions.json.node`（Linux 记为 `primary-runtime` 的 standalone Node 版本），并让 Linux standalone Node 运行时保留 `sharp` / `@img/sharp-*` 原生包（上游原本替换为 Electron sharp，standalone Node 下无法加载） |
| `0005-desktop-linux-release-settings.patch` | `desktop-toolchain-preflight.ts` | 只剩 `rpmbuild` 预检：本次构建选了 rpm 才在打包最前面探 `rpmbuild`。上游 0.3.0 的 `--unsigned` 路径改用 `localUnsignedPackageEnvironment`，不再读 `.env.linux`；原先的 `.env.linux` 模板、Linux 白名单、策略 origin 与包元数据校验均已由上游覆盖或移入 `0003`/`0011` |
| `0006-desktop-package-linux-scripts.patch` | `apps/desktop/package.json`、`scripts/client-build-environment{,.host.spec}.ts`、`packages/client/ui-brand-official/src/client/index.ts` 与其单测 | 上游已占用 `package:linux:x64` / `:local`；本补丁补 `package:linux:{x64,arm64}:unsigned` 与 `:unsigned:dir`（避开命名冲突），并保留未签名 Linux 包的官方品牌层适配（见下） |
| `0007-tests-linux-x64-supported.patch` | `apps/desktop/tests/{desktop-build-paths,package-target}.spec.ts`、`apps/desktop-publisher/tests/desktop-auto-update-environment.spec.ts` | 上游已测试 `linux-x64`；本补丁只补 `linux-arm64` 的目标解析、打包目标与未打包目录断言 |

`0006` 同时负责未签名 Linux 包的品牌层：`package:linux:*:unsigned*` 脚本一律走 `--unsigned`（上游的 `package:linux:x64` / `:local` 原样保留），上游会让未签名包改用 `build --profile local`，若不调整会使侧栏与窗口标题呈现为「本地构建」。因此 `scripts/client-build-environment.ts` 在 `local` profile 补上 `DSH_CLIENT_TITLE`（复用 `OFFICIAL_CLIENT_BUILD_ENVIRONMENT` 常量），`ui-brand-official` 的守卫从「不是 `official` 就返回」改为「**没有**选 profile 才返回」（未选 profile 的纯 web 构建仍留空）；构建记录本身仍保持 `DSH_CLIENT_BUILD_PROFILE: local`，不冒充 `official`，不影响 `pack-local-packages` 与打包记录配对校验。

## 让 Host 跑在真 Node 上（0008–0009）

| 补丁 | 覆盖文件 | 内容 |
|---|---|---|
| `0008-desktop-host-runtime-standalone-node.patch` | `src/node-environment.ts`、`src/host-process.ts`、`src/main.ts`、`desktop-host/src/{index,cli}.ts`、`scripts/node-bin/node`、8 个 spec/e2e | 引入 `DesktopNodeRuntime`；Linux 上 Host 走 primary-runtime 的真 Node（Host 入口把 `process.argv[4]` 记进 `DSH_PRIMARY_RUNTIME`，`runtimeArchivePath()` 位于 `cli.ts`）；`desktop-host/src/{index,cli}.ts` 与 `desktop-cli.spec.ts` 在独立 Node 下改传 `DSH_DESKTOP_NODE_ELECTRON: '0'`，`ELECTRON_RUN_AS_NODE` 只在真 Electron 运行时下设置；node shim 缺 `DSH_DESKTOP_NODE_EXECUTABLE` 时报错退出 78（不再静默 `exec` 空路径，那会打成 `line 6: exec: : not found` 的 exit 127）；`dsh` CLI 在「真目录树」布局下按 `resources/runtime` 找 supportDir（关掉 asar 后原来那段推导会落到 `resources/app/runtime`，见「注意」）。新增 `DesktopNodeRuntime` 与 `desktopNodeRuntime()`；`desktopNodeEnvironment()` 的第一个参数从可执行文件字符串改为该对象，8 个相关 spec/e2e（含 `shared-texture-channel.spec.ts`）里 `DesktopHostProcess` 的 `node` 参数与断言同步更新 |
| `0009-desktop-packaging-host-runtime.patch` | `scripts/dev.ts`、`scripts/smoke-{runtime,prepared-runtime,packaged-runtime}.ts`、`scripts/sign-primary-runtime.ts`、`tests/fixtures/{runtime-payload-smoke,pnpm-smoke}.mjs`、`tests/{prepared-runtime-smoke,smoke-runtime}.spec.ts` | 上游 0.3.0 已有 `unpackedDesktopPaths()`；本补丁在 `smoke-packaged-runtime` 里用它定位未打包目录，Linux 改读 `resources/app`（关 asar 后的真实目录树）并用 `desktopNodeRuntime` 冒烟；`pnpm-smoke` 允许 standalone Node（Linux 没有 `process.versions.electron`）；`dev.ts` 先准备 primary-runtime 再声明 Host 的 Node 版本 |

`0010` 已退役：上游 0.3.0 的 `electron-builder-config` 对「非 Windows 的 unsigned 构建」直接跳过策略，
`validateDesktopPackageEnvironment` 也在 Linux unsigned 时提前返回，因此不再需要 `desktopPlatformEmbedsPolicy()`。
编号不复用。

## 产物与包元数据（0011–0012）

| 补丁 | 覆盖文件 | 内容 |
|---|---|---|
| `0011-desktop-linux-package-metadata.patch` | `desktop-linux-packages.{mjs,d.mts}`、`tests/desktop-linux-packages.spec.ts` | 新增 `resolveDesktopLinuxFormats()`（`DSH_DESKTOP_TARGET_FORMATS`，缺省只出 AppImage）与 `resolveDesktopLinuxPackageMetadata()`（deb/rpm 必须给 `Name <email>` 形式的 maintainer 和绝对 http(s) homepage，两者一起报错） |
| `0012-desktop-build-commit-release-archive.patch` | `desktop-build-commit.{mjs,d.mts}`、`tests/desktop-build-commit.spec.ts` | `readDesktopBuildCommit()` 先认环境里记下的 `DSH_DESKTOP_BUILD_COMMIT` / `_DIRTY`（打包入口读一次、再传给每个子进程，子进程跑在构建树上），没有才读 git checkout，两者都没有才报错。上游从 checkout 构建，distro 打包从 release 源码包构建，后者没有 `.git`，而它的构建树常常就落在打包仓库自己的工作树里（见「注意」） |

`0003` 消费 `0011`：格式选择和包元数据的**规则**只有一份（`0011`），`0003` 拿去配 electron-builder；
`0005` 只用 `resolveDesktopLinuxFormats()` 判断要不要预检 `rpmbuild`。包元数据现在由 `0003` 在生成
配置时校验（`resolveDesktopLinuxPackageMetadata()`），`build.sh` 直接导出 maintainer/homepage，
不再经过 `.env.linux`。

## 让 Linux 也有托盘（0013）

| 补丁 | 覆盖文件 | 内容 |
|---|---|---|
| `0013-desktop-linux-tray.patch` | `src/main.ts`、`src/tray.ts`、`src/background-notice.ts`、`scripts/electron-builder-config.mjs`、`scripts/render-tray-icon.ts`、`tests/main-startup.spec.ts`（应用菜单构建断言改取最后一个首项带 `submenu` 的调用：Linux 在 `refreshApplicationMenu()` 时顺带重建托盘菜单，`lastCall` 会落在托盘菜单上） | 托盘的创建条件从只认 `win32` 放宽到 `win32 \|\| linux`；Linux 的托盘图是 `resources/tray-linux.png`（单张 PNG，托盘宿主自己缩放到面板；**用应用图标自身的留白，不做 Windows 那 20% 放大**，见「注意」）；首次关窗的一次性提示同样覆盖 Linux —— 它的文案本来就是「可在系统托盘中重新打开窗口」，在 Linux 上这句话只有有了托盘才成立；渲染器除 ICO 之外也输出那张 PNG；electron-builder 的 Linux `extraResources` 把它带进产物的 `resources/` |
托盘 PNG 是二进制，`patches/` 装不下：makepkg 用的是 GNU patch，它不支持 git 的二进制补丁。
所以这张图作为普通本地 `source` 走，仓库里存在 `assets/tray-linux.png`，由两条路径各自放进
`apps/desktop/resources/`：PKGBUILD 的 `prepare()`（`makepkg` 路线）和 `scripts/apply-patches.sh`
（CI 与本地 `build.sh` 路线）。刷新它 = 在 `apps/desktop` 里跑 `pnpm run render:tray-icon`，
再把输出的 `resources/tray-linux.png` 拷进 `assets/`（图和 Windows 托盘同源，都是
`resources/icon-windows.svg`）。

## 让插件市场认得宿主版本（0017）

| 补丁 | 覆盖文件 | 内容 |
|---|---|---|
| `0017-desktop-host-resources-path.patch` | `src/node-environment.ts`、`src/main.ts`、`desktop-host/src/index.ts`、2 个 spec | Linux 的 Host 跑在 primary-runtime 的真 Node 上（0008），进程里没有 Electron 的 `process.resourcesPath`，dsh-market 的宿主探测（`dshHostInfo()`，靠它认出 `resources/app/dsh/node_modules/@deepseek-ai/dsh`）两路全落空 → 市场全程「宿主版本未知」。现在 shell 把打包安装的 resources 根随 `DesktopNodeRuntime.resourcesPath` 交给 Host（`desktopNodeEnvironment()` 只对 standalone 运行时展开成 `DSH_DESKTOP_RESOURCES_PATH`），Host 入口在 Electron 之外把它回填成 `process.resourcesPath` —— dsh-market 的 Electron 探测分支原样命中，#778 的嵌套候选天然覆盖本布局。Electron 运行时一字未动：它自带真值，且子进程里的值永远优先 |

`0017` 的每个文件也属于 `0008`，且它的 diff 上下文含 `0008` 新增的行，所以**只有排在 `0008` 之后才成立**
（见开头那条例外）。

## Linux 桌面包不提供独立 CLI（0021）

| 补丁 | 覆盖文件 | 内容 |
|---|---|---|
| `0021-linux-omit-cli.patch` | `scripts/prepare-runtime.ts`、`src/main.ts` 及对应测试 | 保留 Host 需要的 Node 启动脚本，跳过 Linux 的 runtime/cli 目录，并隐藏 AppImage 的命令管理入口。 |

Linux 主窗口和欢迎窗口使用上游自绘控件。上游 CLI 启动脚本依赖 app.asar，与这里的独立 Node 目录布局不兼容。

## Arch 包与 deb/rpm 构建树的差异（无害）

同一份上游代码、两套构建入口（`build.sh` 在 `upstream/` 里出 AppImage / deb / rpm，`makepkg` 在
`pkgbuild/src/deepseek-harness-dsh-<tag>/` 里出 Arch 包）产出的树不逐字节相同。除 `package.json` 里
`dshBuildCommit` 记错那处真缺陷（已由 `0012` 修掉）外，其余差异**全部同源**：客户端打包会把源码
绝对路径写进 CSS-module 产物，路径一变，派生的哈希与清单跟着变。

| 差异 | alpha.2 实测规模 | 为什么无害 |
|---|---|---|
| 打包后 JS 里的 `\0dsh-css:` / `\0dsh-inline-css:` / `\0dsh-global-css:` **绝对路径注释**，以及由它派生的 CSS-module **类名前缀**（`.pnC3sa_row` → `.hlg3va_row`，CSS 正文逐字相同） | 54 个文件（48 × `client.js` + `devtools_app.js` + `client.{excel,frontmatter-fields,pdf,terminal,page}.js`） | 注释是构建期元数据，类名两侧各自自洽 |
| devtools 的**哈希 chunk 文件名** | 94 对改名 | 文件名 = 内容哈希，引用它的清单同步生成 |
| `desktop-runtime.json` / `resource-manifest.json` 里上述文件的 `bytes` / `sha256` | 2 个文件 | 记的是各自树里的真实值 |

另有两处**有意为之**的不同，既不是缺陷也不是疏漏：

- `resources/app/package.json` 的 `homepage` 只在有 fpm 目标（deb/rpm）时写入
  （`electron-builder-config.mjs` 的 `linuxPackages === undefined ? {} : { homepage }`）；Arch 包是
  `--dir` 构建，不需要 deb/rpm 的 control 字段。
- `resources/apparmor-profile` 同理只由 fpm 的 deb/rpm target 拷进 `linux-unpacked`；Arch 包改在
  发行版标准位置提供等价 profile：`/etc/apparmor.d/deepseek-harness`（见 `PKGBUILD` 的 `package()`）。

这些差异都不影响运行：`dshBuildCommit` / `dshBuildDirty` 是上游写进清单的溯源字段（production 上传
据此决定要不要给 `desktop-v<版本>` 打标签），安装树里没有代码读它；`homepage` 只被 electron-builder
用来填 deb/rpm 的 control。

## 注意

- 修改上游行为时，在同一补丁内更新相关测试。可在上游目录执行 `pnpm exec vitest run apps/desktop/tests apps/desktop-host/tests`。
- **`PKGBUILD` 的 `aarch64` 支持只做原生构建。** `build()` 与 `package()` 按 makepkg 的 `$CARCH` 分支：
  `x86_64` → `linux-x64` / `linux-unpacked`，`aarch64` → `linux-arm64` / `linux-arm64-unpacked`
  （arm64 目录名由补丁 `0009` 决定，与 `scripts/verify.sh` 一致）。交叉构建在 prepare 阶段执行目标平台运行时就会失败，CI 的 `arch` job 由 `ubuntu-latest` 与 `ubuntu-24.04-arm` 各自原生出包。
- **同步上游时若某个 spec 的 hunk 合不上，允许先把它摘掉，让核心改动先过去。** 上游重写 `tests/*.spec.ts`
  时，宁可回落到「单测红着、但行为改动完整」，也不要为了保住 hunk 而把行为改动丢掉或跳过。
- **「构建用的 pnpm 入口必须是 JS」是上游遗留的写法，不是我们造成的，我们也没为它加补丁。**
  上游三处 desktop 脚本无条件 `node $npm_execpath`：`apps/desktop/scripts/package-target.ts`、
  `flock-entry.ts`、`dev.ts`。npm 与 corepack 装的 pnpm 入口是 `.mjs`，所以上游 CI 与本机都没事；
  但**官方 standalone 安装器（pnpm.io 首推那条）与 Homebrew 给的是编译好的二进制**，那种 pnpm 交给
  脚本的 `npm_execpath` 就是二进制本身，打包阶段会报 `SyntaxError: Invalid or unexpected token`
  （2026-10-15 在 Ubuntu 26.04.1 的 live VM 里用真实 `build.sh --all` 复现过）。**不加补丁的理由**：
  它不属于 Linux 移植，而且上游一旦自己修，我们的补丁就会变成重复改动、下次同步必然冲突。
  挡在门口的是 `scripts/select-pnpm.sh`（`build.sh` / `dev-desktop.sh` 共用）：选 pnpm 时先照上游
  那三处的写法探一次入口，不合用就退到 `~/.local/share/dsh-pnpm-11`，都没有再打印安装命令。
- **dev 模式也需要 `0001`**——`dev.ts` 虽然不走 `package-target.ts`，
  但会调用 `resolveDesktopBuildTarget()`，Linux 上抛 `unsupported target linux-x64`。
- 上游有手写的 `.d.mts` 声明文件，改 `.mjs` 的 JSDoc **不够**，类型联合必须同步改 `.d.mts`，
  否则 `tsc` 报错。
- **`DSH_DESKTOP_NODE_ELECTRON` 的缺省值必须保持「Electron」**。调用方清空环境时不会带上
  这个变量，缺省若回落到 standalone，macOS / Windows 的包脚本会以 GUI 模式起 Electron。
- **策略 opt-out 已由上游接管（`0010` 退役）。** 上游 0.3.0 的 `electron-builder-config` 对非 Windows 的
  unsigned 构建直接跳过策略，`validateDesktopPackageEnvironment` 也在 Linux unsigned 时提前返回；
  `0003` 不再改策略判断，`0005` 也不再处理 origin。
- **Linux unsigned 路径不再读 `.env.linux`（0.3.0 起）。** 上游用 `localUnsignedPackageEnvironment()` 直接给出
  `DSH_DESKTOP_APP_ID=com.deepseek.harness` 并剥掉发布设置；本项目的 `build.sh` 用 `package:linux:*:unsigned*`，
  maintainer/homepage 直接从环境导出，`DSH_DESKTOP_TARGET_FORMATS` 仍只作为一次构建的选择器（不是发布设置）。
- **Linux 不接上游的 `DSH_PACKAGING_PRESET`。** 预设是给「打包机上的签名凭据」用的；Linux 产物无签名，
  我们的 PKGBUILD 从不设它，`build.sh` 也只走 unsigned 路径。
- **`0012` 是唯一为「非 git 源码」存在的补丁**。上游两条路都要 git：`scripts/build.ts` 经
  `repositoryCommitHash()` 读 `HEAD`（有 `DSH_CLIENT_COMMIT_HASH` 环境变量出口，不用改），
  `apps/desktop/scripts/package-target.ts` 的打包入口无条件调 `readDesktopBuildCommit()`（没有出口，
  所以要 `0012`）。PKGBUILD 从 release 源码包构建，所以两个变量都由它显式给出，`_DIRTY=1` 也是事实
  ——这个构建确实打了补丁。
- **`0012` 的判据必须是「环境变量优先」，不能只作「不是 checkout 时的兜底」。** makepkg 的 `$srcdir`
  是 `pkgbuild/src/deepseek-harness-dsh-<tag>/`，而 `pkgbuild/` 就在本仓库里，
  `git rev-parse --is-inside-work-tree` 探针会成功，于是「先探针」的写法把**本仓库的 HEAD** 当成
  上游提交写进 `dshBuildCommit`：alpha.2 那份 Arch 包实测记 `a99ac6be…`，应记 `d7432673…`
  （deb/rpm/AppImage 不受影响，`build.sh` 从 `upstream/` 构建、根本不设这两个变量）。
- **`runtime:native-packages` 在 0.3.0 已支持 Linux ELF。** `matchingArchitecture()` 现在按 ELF64 头识别
  `EM_X86_64` / `EM_AARCH64`；当前工作区仍无 `dsh.native` 声明，`prepare:dsh` 在 Linux 上照常跳过，
  后续若有包启用该字段，现有分支已能校验。
- **`dsh` CLI 找 runtime 的路径取决于 asar 开不开（`0008` 的教训）。** `apps/desktop-host/src/cli.ts`
  自己推 supportDir：打成 asar 时 payload 在 `resources/app.asar/dsh`，runtime 就挨着归档文件
  （`resources/runtime`）；Linux 关掉 asar 后 payload 是真实的 `resources/app/dsh`，同一段推导
  会指向 `resources/app/runtime` —— 那里没有 pnpm，`dsh … plugin` 直接 `MODULE_NOT_FOUND`。
  所以非 asar 分支改为上一级找 `resources/runtime`。上游 0.2.1-alpha.2 新增的打包后冒烟
  （直接跑 `resources/app/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js plugin …`）
  正好踩在这个入口上，才把它暴露出来。
- **可见性问题先用 `isVisible()` 量，别先猜合成器（`0015` 留下的手法，该补丁已随 0.2.2-alpha.2 作废）。**
  用 `--remote-debugging-port=9222 --inspect=9229` 起应用，从主进程读 `BrowserWindow.getAllWindows()`：
  当年关窗后浮层窗口存在、`modal: true`、内容与按钮位置都对，但 `isVisible()` 是 `false`；手动 `show()`
  一次即正常显示且可用鼠标点。Debian 13（GNOME 48.7）与 Ubuntu 26.04（GNOME 50.1）都如此 —— 结论是
  Wayland 下不报首帧，补丁加了一次 `did-finish-load` 的兜底。0.2.2-alpha.2 上游把浮层换成
  `WebContentsView`（挂在主窗口里、没有自己的窗口生命周期），这条路径整体消失，补丁因此作废。
- **托盘的依赖问题全在 ELF 之外。** 实测（Electron 44 二进制）：Linux 托盘走进程内的
  StatusNotifierItem（二进制里有 `StatusIconLinuxDbus`、`org.kde.StatusNotifierWatcher`），
  全库没有 `appindicator` 字样，`ldd` / `NEEDED` 里也没有，所以**不需要** libappindicator。
  但托盘菜单要 `libdbusmenu-glib.so.4`——那个库名和 `dbusmenu_*` 符号名都在二进制里，
  却不在 `NEEDED` 里（1519 个未定义动态符号里没有它），即 dlopen。缺了它图标照出、菜单是空的，
  等于没有退出入口，而 `ldd` 和 namcap 都看不见，所以它由 PKGBUILD 显式写进 `depends`。
- **Linux 上可靠的是托盘菜单，不是单击图标。** 实测把 SNI 的 `Activate` 调过去，Electron 的
  `tray.on('click')` 没有触发（StatusNotifierItem 宿主有权把左键用来弹菜单）。`DesktopTray`
  保留 click 处理是给 Windows 的；Linux 上「打开」走右键菜单，`verify.sh --runtime` 也是按
  菜单里的条目来断言。
- **托盘美术在 Linux 上刻意与 Windows 不同，Windows 那份一个字都没动。** 上游的 `tray-glyph`
  组只含鲸鱼（底在组外），渲染 Windows ICO 时会被绕方块中心放大 20% —— 因为 Windows 托盘逻辑
  尺寸是 16px，不放大就看不清。Linux 不同：托盘宿主按面板尺寸自己绘制（KDE 是 22px），1.2× 在
  那里会显得鲸鱼顶满方块。所以 `renderLinuxTrayIcon()` 按原比例渲（保留应用图标自身的留白，
  与启动器/任务栏图标观感一致），底图仍然保留，深浅面板都还有对比度。两边同源（都用
  `resources/icon-windows.svg`），改动只在渲染参数上。
