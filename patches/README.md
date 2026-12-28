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
| `0003-electron-builder-linux-configuration.patch` | electron-builder 配置、类型与测试 | Linux 关闭 asar 供独立 Node 读取目录，保留原有 icon-macos.svg 应用图标。使用上游默认 AppImage 目标。 |
| `0004-prepare-target-electron-distribution.patch` | `prepare-dsh.ts`、`prepare-runtime.ts`、`runtime-file-policy.ts`、`tests/runtime-file-policy.spec.ts` | 上游已在 `prepare-runtime` 里按目标平台准备 Electron 并让 `prepareCli` 支持 Linux；本补丁把 Host 运行时（`desktopNodeRuntime`）接进 `prepare-dsh` 的打包期 pnpm/冒烟与 `prepare-runtime` 的 `versions.json.node`（Linux 记为 `primary-runtime` 的 standalone Node 版本），并让 Linux standalone Node 运行时保留 `sharp` / `@img/sharp-*` 原生包（上游原本替换为 Electron sharp，standalone Node 下无法加载） |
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
