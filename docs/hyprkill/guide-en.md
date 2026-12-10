# HyprKILL on Fedora

HyprKILL is a Fedora overlay for pixe71’s Hyprixe and its UWSM
session. It provides industrial desktop styling, five colour variants,
six original wallpapers, GTK controls and independent power policies.

Start from the [Hyprixe Fedora profile](../wiki/Fedora-Installation.md).
After logging in to Hyprland under UWSM, run the dependency check and review
the planned changes.

```bash
./install-hyprkill.sh doctor
./install-hyprkill.sh install --dry-run
./install-hyprkill.sh install
hyprkill control
hyprkill-theme list
hyprkill-power status
```

Run `hyprkill-theme apply industrial` to change colours, or
`hyprkill-theme wallpaper IMAGE` to select an image independently.
`hyprkill-theme default` restores Inferno and its bundled image.
Use `hyprkill-power set eco`, `balanced` or `performance` to choose a
desktop and system policy. Automatic battery switching is opt-in.

Backups and uninstall use the upstream Fedora deployment journal. Run
`hyprkill restore --list` to list overlay transactions, `hyprkill restore
--dry-run` to review the latest restore, and `./install-hyprkill.sh uninstall`
to return to the original Hyprixe files. An offline restore from a fallback
desktop is available with `--offline`. Keep the checkout for those operations.

Generate the optional greeter with
`python3 -B tools/build-hyprkill-sddm.py build/hyprkill`, then preview it
using `sddm-greeter-qt6 --test-mode --theme build/hyprkill`.
The installer leaves the existing login manager in place.

See the [French guide](guide-fr.md) for all settings and known limits,
the [validation report](validation-fr.md) for the hardware checklist,
and the [performance report](performances-fr.md) for measured data.
