# HyprKILL

![HyprKILL Inferno Premium](docs/hyprkill/artwork/inferno-premium.svg)

[Inferno Premium](docs/hyprkill/inferno-premium.md) ·
[Customization](docs/hyprkill/customization.md)

[Français](README.md)

HyprKILL is an industrial, retro Hyprland desktop for Fedora Workstation 45
under UWSM. It ships original static ASCII wallpapers, a compact Waybar,
a native GTK control centre, and three desktop power profiles.

## Install on Fedora

Preview the Fedora core and HyprKILL overlay before installing. The
`--with-copr` option explicitly selects the compositor package source.
For an existing Fedora Hyprixe installation, run `./install-hyprkill.sh
install --dry-run` and then `./install-hyprkill.sh install`.

```bash
./install-hyprkill.sh bootstrap --dry-run --with-copr
./install-hyprkill.sh bootstrap --with-copr
hyprkill control
```

[English guide](docs/hyprkill/guide-en.md) · [Performance](docs/hyprkill/optimization.md) ·
[Benchmarks](docs/hyprkill/benchmarks-v0.2.0.md) · [Recovery](docs/hyprkill/security.md) ·
[Changelog](CHANGELOG.md)

HyprKILL uses the session and deployment core of
[Hyprixe by pixe71](https://github.com/pixe71/Hyprixe/tree/feature/fedora-profile).
[Architecture](docs/hyprkill/architecture.md) · [Credits](CREDITS.md)
