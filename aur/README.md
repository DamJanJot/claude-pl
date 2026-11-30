# AUR package

Files for the [`claude-pl`](https://aur.archlinux.org/packages/claude-pl) AUR package.

The package installs the installer and add-on into `/usr/share/claude-pl` and adds the
`claude-pl-setup` command. Each user then runs `claude-pl-setup` (without `sudo`) to create
their own Claude PL copy. It depends on `claude-desktop`, which every Claude Desktop AUR
package provides (all of them install into `/usr/lib/claude-desktop`).

## Releasing a new version

1. Tag the release on GitHub (`vX.Y.Z`).
2. In `PKGBUILD`, set `pkgver`, reset `pkgrel=1`, then update the checksum and `.SRCINFO`:

   ```bash
   updpkgsums
   makepkg --printsrcinfo > .SRCINFO
   ```

3. Copy `PKGBUILD`, `claude-pl.install` and `.SRCINFO` into the AUR clone
   (`git clone ssh://aur@aur.archlinux.org/claude-pl.git`), commit and push.
