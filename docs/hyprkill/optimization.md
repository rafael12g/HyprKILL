# HyprKILL performance and efficiency

The reference target is a Fedora Workstation 45 UWSM session on the Lenovo
LOQ 15IAX9I. The desktop goal with five controlled, light Brave tabs is
2 GiB system memory used, measured as MemTotal minus MemAvailable.
[Initial audit](memory-audit.md) · [Measurements and protocol](benchmarks-v0.2.0.md)

## Profiles

| Policy | ECO | BALANCED | PERFORMANCE |
|---|---|---|---|
| Built-in display | Advertised 60 Hz at current resolution | Configurable advertised refresh rate | Highest advertised refresh rate at current resolution |
| Composition | Opaque, no animations, no blur, no shadows | Light animations | Faster animations, optional effects |
| Fedora power profile | power-saver | balanced | performance |
| Waybar | Slower updates and native sensors where detected | Full telemetry | Full telemetry |

Profiles keep the existing scale, monitor layout, desktop theme and personal
Lua overrides. External displays keep their own configuration. Graphics
device selection is a separate opt-in. The session keeps the existing static
ASCII image assets and wallpaper service.

`hyprkill power set eco` checks the actual Fedora power profile through D-Bus
before committing the desktop settings. The setter reads the profile back
and attempts restoration on mismatch. The same D-Bus interface works with
tuned-ppd. Keep one system power-policy provider. Automatic switching is
opt-in using `hyprkill power auto on`. It retains the existing UWSM-scoped
45-second systemd timer. Its D-Bus event replacement needs validation against
adapter, suspend and resume events on the reference session.

## Changes supported by measurements

1. **Fallback battery reading.** Reduce Python startup overhead by bypassing
   profile and theme initialization for the standalone Waybar discharge
   command. The per-call median fell from 107.8 to 66.2 ms across three
   paired series. Native Waybar battery readers already bypass this command.
2. **Optional application cleanup.** The Fedora solver estimated 13 MiB of
   installed disk space for GNOME Software and its language pack. Runtime
   memory savings depend on whether the software was running.

Potential system RAM benefits from Brave tab discard and the real session's
graphics and background workload have yet to be ranked by measurement.
Swap, zram, reclaim, hardware acceleration, Turbo Boost and Fedora system
services retain their existing policy. Keep notifications, network,
Bluetooth, PipeWire, clipboard history, Polkit, screen lock, secrets,
portals, Dolphin, Kitty, and XWayland available.

## Native control centre

The Performance tab reads Linux counters and the latest local benchmark
results in a worker while the tab is visible. It includes a profile shortcut,
GPU audit, Brave settings audit and cleanup audit. The control application
can be closed between uses. Measurements limited by permissions are
reflected in the CLI benchmark's sampled and visible PID counts.

## Cleanup

Review active services and candidate processes with `hyprkill cleanup audit`.
Then request a DNF transaction preview, for example
`hyprkill cleanup plan gnome-software`. The output gives the complete removal
set and installed byte estimate. The allowlist covers GNOME Software, KDE
Discover and the Baloo indexer itself. It excludes shared libraries and
PackageKit. Other components require new evidence and a separate review.
`hyprkill cleanup apply gnome-software` prompts before replaying the strict
transaction through sudo and DNF5. Fedora still applies its own protections.
Record DNF's transaction ID. Use `hyprkill cleanup restore ID` to inspect and
undo an allowlisted removal. Restoration depends on RPM availability.
