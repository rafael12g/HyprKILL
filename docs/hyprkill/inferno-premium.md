# Inferno Premium

Inferno Premium applies the HyprKILL design system to the Fedora overlay.
The default is an opaque instrument bar, a native GTK settings window and a
separate compact control window. The same colors carry through Rofi, SwayNC,
Kitty, Hyprlock, the session menu and the optional SDDM greeter.

| Surface | Entry point |
| --- | --- |
| Overview and settings | `hyprkill control` |
| Quick controls | Waybar's square control button or `hyprkill control --quick` |
| Application search | `Super+Space` or the HyprKILL label on Waybar |
| Notifications | Waybar's notification dot |
| Session actions | `Super+Backspace` or Waybar's power icon |
| Theme choices | Appearance or `hyprkill theme list` |

Quick controls use NetworkManager, BlueZ, WirePlumber, brightnessctl and
SwayNC. Missing devices or services leave their controls unavailable. The
refresh selector configures Balanced mode from the panel's announced modes.
Night light is conditional on an existing hyprsunset session.

SwayNC uses the urgency provided by the notification protocol. Application
icons and titles carry the difference between routine success, warnings and
errors. Critical urgency persists until dismissed, and remains distinguishable
without relying on the accent color alone.

## Update and restore

Preview the Fedora overlay from this checkout.

```bash
./install-hyprkill.sh update --dry-run
./install-hyprkill.sh backup
./install-hyprkill.sh update --offline
```

The existing installer checks managed files for conflicting personal edits.
The offline update stages files without restarting the graphical services.
Log in again when convenient to load the updated desktop. The wallpaper
stays at the chosen path and is still displayed by the existing awww service.

To inspect and restore the previous overlay from a TTY, run
`./install-hyprkill.sh restore --list --offline`, then
`./install-hyprkill.sh restore --dry-run --offline` and
`./install-hyprkill.sh restore --offline`.

Build a local greeter in a new directory with
`python3 tools/build-hyprkill-sddm.py /tmp/hyprkill-greeter`. Open the
preview with `sddm-greeter-qt6 --test-mode --theme /tmp/hyprkill-greeter`.
The greeter build is independent of the installed display manager.

[Design system](design-system.md) · [Customization](customization.md) ·
[Visual checks](visual-validation.md) · [Performance](performance-impact.md)
