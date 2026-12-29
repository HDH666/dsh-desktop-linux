# DeepSeek Harness · Linux ARM64 AppImage

**中文** | [English](README.en.md)

这个 Fork 从 [DeepSeek Harness 官方源码](https://github.com/deepseek-ai/deepseek-harness/tree/c66d0951286d8351e85186dc50d660ae2703ba4c) 构建非官方、未签名的 ARM64 AppImage，目标系统为银河麒麟 V10 ARM64。版本和补丁摘要见 [PKGBUILD](PKGBUILD)，适配说明见[补丁清单](patches/README.md)。

## 下载与启动

在 [GitHub Actions](https://github.com/HDH666/dsh-desktop-linux/actions/workflows/build.yml) 选择对应提交的成功构建，下载并解压 `DSH-arm64`。在只含这次安装包和 SHA256SUMS 的文件夹中执行以下命令。校验失败时停止。

```bash
sha256sum -c SHA256SUMS &&
chmod +x ./*.AppImage &&
./*.AppImage
```

如果挂载失败，在空的工作目录中放入已校验的安装包，执行以下命令。解包后请保留整个 squashfs-root 文件夹。

```bash
./*.AppImage --appimage-extract &&
./squashfs-root/AppRun
```

使用普通用户启动。若出现沙箱错误，先检查系统策略和错误日志。

## 桌面行为

- 银河麒麟 ARM64 在 Wayland 会话中检测到 `DISPLAY` 时默认走 XWayland，兼容 Fcitx 中文输入。可用 `--ozone-platform=wayland` 切回原生 Wayland。缩放和 GPU 设置保持原样。
- 沿用官方 Linux 的应用图标、窗口按钮、托盘和关闭逻辑。点击主窗口 × 或用 Ctrl+W 关闭工作区时，托盘可用就隐藏，否则最小化。原生关闭事件会请求退出。
- 托盘菜单可重新打开窗口或退出。托盘是否显示取决于桌面环境。
- 桌面后端通过随包 Node 加载原生模块。这个版本不提供独立 CLI 或安装命令菜单。

## 构建

向 master 提 PR 时自动运行 **检查与构建**。仅改文档或测试时跳过 ARM64 打包。合并后不重复构建。手动运行 **发布** 时填写成功的构建运行编号，默认只验证，勾选确认后才创建预发布。仅复用与 master 代码树一致的本仓库产物，过期后可在 master 手动运行 **检查与构建**。文件名示例为 `DSH-0.4.1-alpha.1-arm64.AppImage`。

如需本地构建，在原生 Linux aarch64 主机上使用官方 Node 24.22.3 或同系列更新版本、pnpm 11.28.5、Git、Python 3、PyYAML 和 binutils。使用全新的检出目录。

```bash
./scripts/check-static.sh
./scripts/fetch-upstream.sh
./scripts/apply-patches.sh
pnpm --dir upstream install --frozen-lockfile
./scripts/build.sh
./scripts/verify.sh
```

输出目录为 `upstream/apps/desktop/.desktop-build/targets/linux-arm64/unsigned-artifacts/`。CI 检查 ELF、glibc、原生模块和图标，并在 Xvfb 下解包启动。该启动测试关闭了沙箱和 GPU，不能确认麒麟真机默认环境下的兼容性。
CI 还会实际挂载 AppImage，验证 bubblewrap 只读模式、工作区写入和临时目录隔离。

## 许可

本仓库的打包脚本与补丁采用 [MIT 许可](LICENSE)。上游应用和依赖沿用各自的许可证。
