# Inferno Premium design system

The interface uses an opaque material hierarchy. Obsidian is the outer shell,
Carbon the navigation plane, Surface the working face and Raised Surface the
interactive plane. Steel separates panels. Blood is a narrow identifying mark.
Ivory and Ash carry primary and secondary text.

Keep one renderer in `common/hyprkill/design.py` and the tokens in
`common/hyprkill/design/system.json`. Build native controls around shared
tokens and keep component layouts in their own formats. This retains the
existing Waybar, GTK, Rofi, SwayNC, Hyprland and Kitty entry points and the
transactional wallpaper and theme engine.

Use Noto Sans for labels and headings, JetBrains Mono for readouts and the
terminal, and Symbols Nerd Font Mono where Waybar requires a font glyph.
Use 4, 8, 12, 16, 24 and 32 px increments for spacing. Focus uses a clear
keyline, selected items use a surface shift and a left marker, and urgency
uses a distinct glyph or existing status label as well as color.

The reference layout is a 1280 × 720 logical desktop. A narrow instrument strip
has workspaces and task buttons at the left, a time readout in the center and
the essential controls at the right. GTK uses a sidebar and scrollable work
area. Quick controls use the same GTK styles and launch on demand. Rofi opens
an opaque search surface with a command rail and an application list.

Verify palette roles and rendered resources for every variant. Verify
wallpaper switches independently from palette changes. Compare rendered
components in an isolated compositor before retesting the physical desktop.
