# Initial audit

The baseline is GitHub main at `73c7eff5c23b0b47d8b5244602831c0c42619c6f`. The
working tree was clean before switching to `feature/extreme-efficiency`.
The original package, unit-file and autostart inventories, raw counters and
private user configuration snapshots were captured outside the repository.

| Evidence | Initial observation |
|---|---|
| OS | Fedora Workstation 45, kernel 7.2.11-300.fc45.x86_64 |
| Installed RPM entries | 2,864 |
| Swap | 8,388,604 KiB configured, 0 KiB used at the initial sample |
| zram | 4,096 bytes original, 80 bytes compressed, 12,288 bytes allocated |
| Battery | BAT1, 54.46 Wh full, AC online and charging |
| Intel UHD | PCI 0000:00:02.0, card1 in this boot, internal eDP connected and enabled, runtime PM auto and active |
| Intel Arc | PCI 0000:03:00.0, card2 in this boot, no enabled connector observed, runtime PM on and active |
| Browser | Brave 159.1.101.63 from RPM |
| Visibility | Host memory and device counters readable. Process namespace confined, compositor socket and system/user D-Bus unavailable. |

The initial single sample was approximately 4,557 MiB of system memory used
(`MemTotal - MemAvailable`). The visible PIDs do not include the desktop or
Brave, so this sample cannot be assigned to an idle desktop or a browser
workload. System and user service *definitions* were inventoried. Live
activation and full PSS attribution require an ordinary session terminal.
Earlier project readings in [performances-fr.md](performances-fr.md) include a
Brave snapshot around 2,094 MiB PSS. They used a different, uncontrolled
workload, so use them to prioritize investigation rather than as an A/B
baseline.

## Ownership and dependencies

The shared Hyprixe core provides the compositor Lua graph, UWSM targets,
PipeWire integration, Waybar, SwayNC, Polkit launcher, desktop utilities,
deployment journal, localization and theme engine. Fedora supplies the RPM
integration and desktop services. HyprKILL adds the theme, static ASCII
assets, GTK control centre, power policy and Waybar overlay. The Fedora RPM
lists and the inherited build scripts distinguish runtime from optional
SDDM, VMware and audio components.

GNOME Software, KDE Discover components, Baloo libraries and the GNOME, KDE,
GTK and Hyprland portals are installed. Installation alone cannot establish
whether a service is active or whether a package is safe to remove. A full
session audit needs live service state and the actual DNF transaction. Keep
the portal selected for file pickers and screen sharing, the Polkit agent,
secret storage, lock screen and recovery access.

## Measurement rules

Record system used and available memory, swap occupancy and zram original,
compressed and physical byte counts separately. Sum PSS only across
accessible PIDs and record coverage alongside the result. PSS does not
account for all kernel, GPU and cache allocations. Compare only with the
same workload and sampling policy. Record PSI and latency before considering
changes to reclaim or compression settings.
