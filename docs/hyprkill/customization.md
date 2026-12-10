# Customize Inferno Premium

## Themes and wallpaper

Inferno uses black and ivory with a small red mark. Heresy uses warm aubergine
surfaces and soft ivory. Violence uses graphite and warm instrument markings.
Fraud uses slate and cold steel. Limbo uses warm ivory panels and dark text.
Monochrome, Industrial, Cold Steel and Dynamic retain their existing IDs.

```bash
hyprkill theme apply heresy
hyprkill theme accent '#C83A52'
hyprkill theme default
```

All three commands preserve the selected wallpaper. To choose a new wallpaper
and theme in the same transaction, use
`hyprkill theme apply heresy --wallpaper /absolute/path/to/image.png`.
`hyprkill theme wallpaper-default` explicitly selects the bundled wallpaper.

Add built-in themes under `themes` in `common/hyprkill/design/system.json`.
Each variant overrides a subset of the base roles. Check foreground and
secondary text contrast against its surfaces with the HyprKILL tests.

## Appearance preferences

Appearance provides Waybar height and layout, a date toggle, accent,
window gaps, border width, opacity and effect level. Instrument puts auxiliary
sensors in a drawer. Minimal also collapses the taskbar into the tray drawer.
Compact saves space for the essential meters. Technical brings CPU, RAM and
temperature into view. Narrow outputs use the compact arrangement automatically.

Off removes HyprKILL transitions. Precise uses short workspace and window
animations. Cinematic uses the longer timing and enables the extra decoration
only in Performance. ECO disables all three levels of effects and enforces
fully opaque windows.

Define optional Inferno palette and font overrides in
`${XDG_CONFIG_HOME:-$HOME/.config}/hyprkill/appearance.json`.

```json
{
  "fonts": {"ui": "Noto Sans", "heading": "Noto Sans", "mono": "JetBrains Mono"},
  "palette": {"blood": "#d51b32"},
  "hidden_modules": ["bluetooth"]
}
```

Use installed font families. Optional entries for `hidden_modules` are
`cpu`, `memory`, `custom/temperature`, `bluetooth`, `backlight`,
`custom/discharge`, `wlr/taskbar` and `custom/traylauncher`. Run an offline overlay update to regenerate
installation-time CSS and application assets. The color renderer validates
contrast before publishing a theme. Keep user-owned compositor adjustments in
`hypr/UserConfigs/hyprkill.lua`, bindings in `user_keybinds.lua`,
autostart entries in `hyprkill-autostart.list` and Kitty overrides in
`kitty/conf.d/*.conf`.

## Application themes

The overlay builds GTK 3 and GTK 4 palette files under
`$XDG_DATA_HOME/themes/HyprKILL` and installs the Fedora KDE color scheme
and Kvantum assets using the existing application theme mechanism. GTK 4
applications may use libadwaita's own color policy. Live HyprKILL theme
changes regenerate the session palette and Kitty colors. Standalone
application themes use the Inferno palette at installation time.

For Brave, load the unpacked packaged theme from
`$XDG_DATA_HOME/hyprkill/ui/brave` through the browser's extension UI.
The VS Code file `hyprkill/ui/editors/workbench-colors.json` contains
`workbench.colorCustomizations` settings for optional manual use. These
assets leave the user's profile and extensions in their original locations.
