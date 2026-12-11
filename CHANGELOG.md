# Changelog
## Project Ultralight

- Add an optional Ultralight desktop profile with native sensor fallback and lower polling rates.
- Add a reversible profile journal and read-only system, memory, device and Codex audits.
- Extend benchmark exports with observed peaks, p95, workload checks and swap growth.
- Build the supported Rofi in Fedora CI while keeping a stock parser and localization check.


## Inferno Premium

- Apply the shared industrial typography, spacing and semantic colors to the Fedora overlay.
- Add four responsive Waybar layouts, a GTK settings sidebar and on-demand quick controls.
- Add Heresy, Violence, Fraud and Limbo while keeping existing theme IDs.
- Refresh the launcher, notifications, terminal, lock screen, optional greeter and confirmed session menu.
- Keep palette changes independent from wallpaper updates.

## 0.2.0

- Add a GTK Performance tab for system measurements and diagnostic actions.
- Add benchmark capture and exports for memory, process PSS, swap, zram,
  CPU, display conditions and battery energy.
- Add an optional Brave settings journal with three Memory Saver profiles.
- Add hybrid GPU diagnostic commands and reversible UWSM GPU selection.
- Add reviewable Fedora DNF5 cleanup plans with strict transaction replay.
- Verify Fedora power profile changes with a D-Bus read-back.
- Reduce startup cost for the Waybar fallback battery helper.
- Validate rendered Lua for every bundled theme and test deployment in an
  isolated HOME.
- Add an installer entry point for the Fedora core and HyprKILL overlay.

The controlled A/B measurement covers the fallback telemetry process. The
full desktop and battery acceptance matrix still needs validation in a
live Fedora UWSM session.
