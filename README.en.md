# DeepSeek Harness · Linux ARM64 AppImage

[中文](README.md) | **English**

This fork builds an unofficial, unsigned ARM64 AppImage from [DeepSeek Harness source](https://github.com/deepseek-ai/deepseek-harness/tree/c66d0951286d8351e85186dc50d660ae2703ba4c) for Kylin V10 ARM64. See [build.conf](build.conf) for the pinned revision and checksums and [the patch list](patches/README.md) for details.

## Download and launch

Download the `.AppImage` and `SHA256SUMS` from the same [release](https://github.com/HDH666/dsh-desktop-linux/releases). Quit the old version from the tray before upgrading. Put both files in an empty folder and run these commands as a regular user.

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

[Check and build](https://github.com/HDH666/dsh-desktop-linux/actions/workflows/build.yml) runs on PRs. Test builds are available as `DSH-arm64` artifacts. For releases, manually select a successful build matching the master tree. Verification is the default.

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
