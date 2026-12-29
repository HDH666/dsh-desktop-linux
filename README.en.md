# DeepSeek Harness · Linux ARM64 AppImage

[中文](README.md) | **English**

This fork builds an unofficial, unsigned ARM64 AppImage from [DeepSeek Harness source](https://github.com/deepseek-ai/deepseek-harness/tree/c66d0951286d8351e85186dc50d660ae2703ba4c) for Kylin V10 ARM64. See [PKGBUILD](PKGBUILD) for the pinned revision and checksums and [the patch list](patches/README.md) for details.

## Download and launch

Select a successful build for the desired commit in [GitHub Actions](https://github.com/HDH666/dsh-desktop-linux/actions/workflows/build.yml). Extract the `DSH-arm64` artifact into its own directory. Run the following commands there. Stop if verification fails.

```bash
sha256sum -c SHA256SUMS &&
chmod +x ./*.AppImage &&
./*.AppImage
```

If mounting fails, put the verified executable in a fresh directory and run the following commands. Keep the entire squashfs-root directory.

```bash
./*.AppImage --appimage-extract &&
./squashfs-root/AppRun
```

Run as a regular user. For sandbox errors, check system policy and logs first.

## Desktop behavior

- On Kylin ARM64, Wayland sessions with `DISPLAY` set default to XWayland for Fcitx input. Pass `--ozone-platform=wayland` to use native Wayland. Scaling and GPU settings are unchanged.
- The app uses upstream Linux icons, window controls, tray and close handling. When closing the workspace with × or Ctrl+W, it hides if the tray item is available and minimizes otherwise. Native window close events request a quit.
- Use the tray menu to reopen or quit. Tray availability depends on the desktop environment.
- The desktop Host loads native modules with the bundled Node runtime. The package omits the standalone CLI and command installation menu.

## Build

PRs to master run **检查与构建** (check and build). Docs-only and test-only changes skip packaging. Merging triggers no rebuild. Run **发布** (release) manually with the successful build run ID. It only verifies by default. Confirm publication to create a prerelease using the same repository artifact matching the master tree. If it expires, run **检查与构建** on master. Example filename is `DSH-0.4.1-alpha.1-arm64.AppImage`.

Local builds require a fresh checkout on native Linux aarch64, official Node 24.22.3 or a later 24.x release, pnpm 11.28.5, Git, Python 3, PyYAML and binutils.

```bash
./scripts/check-static.sh
./scripts/fetch-upstream.sh
./scripts/apply-patches.sh
pnpm --dir upstream install --frozen-lockfile
./scripts/build.sh
./scripts/verify.sh
```

Find the output in `upstream/apps/desktop/.desktop-build/targets/linux-arm64/unsigned-artifacts/`. CI checks ELF files, glibc, native modules and the icon. It launches the extracted app under Xvfb with sandboxing and GPU acceleration disabled. Default launch settings still need testing on Kylin hardware.
CI also mounts the AppImage to test Bubblewrap read-only mode, workspace writes and temporary directory isolation.

## License

The packaging scripts and patches use the [MIT license](LICENSE). Upstream software and dependencies retain their own licenses.
