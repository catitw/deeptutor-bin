# deeptutor-bin

Arch Linux `PKGBUILD` for [Open DeepTutor](https://github.com/HKUDS/DeepTutor) desktop client (x86_64), repackaged from the official upstream `.deb` release.

## Install / Upgrade

```bash
git clone https://github.com/catitw/deeptutor-bin.git
cd deeptutor-bin
makepkg -si
```

To upgrade later:

```bash
cd deeptutor-bin
git pull
makepkg -si
```

## Notes

- **Executable**: `/usr/bin/open-deeptutor` (keeps `/usr/bin/deeptutor` free for the Python CLI).
- **Custom Electron flags**: add one flag per line to `~/.config/open-deeptutor-flags.conf` (comments starting with `#` are ignored). Example for native Wayland + IME:
  ```text
  --ozone-platform-hint=auto
  --enable-wayland-ime
  ```
- **User data & bundled runtime**: stored under `~/.config/Open DeepTutor/` (`workspace/`, `runtimes/`, `logs/runtime.log`).
- **Auto-update**: `.github/workflows/update.yml` checks `HKUDS/DeepTutor` daily via the GitHub Releases API, reads the asset `sha256` digest directly (without downloading the `.deb`), updates `PKGBUILD`, and regenerates `.SRCINFO`.
