# Inferno Premium visual validation

Rendered the Fedora overlay in an isolated HOME, with a second Hyprland
instance and private session D-Bus. Used a 1920 × 1080 virtual output at
scale 1.5 and 60 Hz. The live desktop stayed on its original deployment.

The local validation gallery contains genuine screenshots of the baseline
desktop, settings and launcher, plus the revised desktop, settings, quick
controls, launcher, SwayNC history, session menu and SDDM running in test
mode. The gallery stays in the local audit directory because it uses the
active user's wallpaper and the greeter reads local account names.

The live awww query identified the same wallpaper path before and after.
The file's SHA-256 matched the saved hash and the bundled wallpaper
directory had an empty Git diff. The wallpaper was displayed through
awww rather than written into any generated shell surface.

## Coverage

- Native Lua compilation and Hyprland parsing for generated configurations.
- Waybar startup in Instrument, Minimal, Compact and Technical, Rofi loading,
  native GTK CSS parsing, SwayNC history and a standalone SDDM preview.
- Waybar rendering at 1080p with scales 1, 1.25, 1.5 and 2, at 1440p with
  the compositor's effective scale of 1.6, and at 4K with scale 2.
- French GTK navigation and controls, plus English, Spanish and German
  quick controls. The project catalogs were validated for all four languages.
- Confirmation commands, backup and restoration syntax in an isolated HOME.
- Hyprlock acquired the lock and reached the PAM password prompt on the isolated compositor.

Physical multi-monitor behavior, panel and application layouts across
additional scale factors, PAM authentication, suspend and resume, and
daily use across third-party applications still need interactive checks.
