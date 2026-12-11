# Fedora system audit

The host reported Fedora Workstation 45 x86-64, kernel 7.2.11-300.fc45,
Hyprland 0.57.2, UWSM 0.27.2, TuneD and tuned-ppd 2.28.0, Mesa 26.2.3,
Brave 159.1.101.63 and Codex CLI 0.175.0. Firmware DMI reported Lenovo LOQ
15IAX9I and the CPU reported 12 online logical CPUs for an i5-12450HX.
The eDP panel was 1920 × 1080 at approximately 60 Hz and scale 1.5.
BAT1 reported 54.46 Wh full charge capacity. It was not discharging.

Use `hyprkill optimize audit` for the combined report. Its sections can
also run individually, including `memory`, `cpu`, `gpu`, `browser`,
`codex`, `services`, `startup` and `devices`. Startup inventories loaded
units, unit files, timers, sockets, D-Bus service files and XDG autostart.
The live audit also collected RPM inventory and system/user D-Bus ownership.
Process records omit arguments and environment variables. Keep raw
cgroup paths and local service names in a private report directory.

| Area | Finding | Decision |
| --- | --- | --- |
| Test infrastructure | Two Weston renderers and ten wsdd children survived isolated Inferno previews | End only the verified preview processes and remeasure |
| Brave | About 1,535 MiB visible PSS in the unrestricted current workload | Compare the built-in settings in a separate profile with the exact five pages |
| Codex | About 655 MiB visible PSS across identified Codex trees in the concurrent live workload | Measure one ready terminal and a fixed light task independently |
| User services | Akonadi, KDED and Calendar Reminder were active. The MySQL process was present while the system mysqld unit was inactive | Attribute to the user slice before proposing a change. Keep calendar, mail and wallet functionality available |
| GNOME Software | Cached DNF transaction lists two packages, 13 MiB installed disk and no matching running process | Pending optional package review. No established RAM saving |
| Graphics | XWayland had one mapped client, xwaylandvideobridge | Keep the bridge until screen sharing has been tested without it |
| GPU | Hyprland already used the Intel UHD and the Arc was active with runtime policy `on` | Existing UWSM override preserved. A short supervised auto trial reached D3hot, then restored on |
| CPU | EPP reported `power` on all 12 logical CPUs in ECO | Keep TuneD/tuned-ppd as the sole system policy. No affinity or turbo changes without repeatable energy and latency gains |
| Memory | zram occupied zero swap in the captured window, swappiness was 60 and MGLRU reported 0x0007 | Keep the current kernel and swap configuration |
| Core services | Portals, PipeWire/WirePlumber, Polkit, NetworkManager, updates and notification services are in scope for measurement | Preserve activation and availability |
| Peripherals | Read-only inventory includes display brightness, storage, network and Bluetooth runtime state | Change individual controls only when on-battery results justify the tradeoff |

Common kernel data was readable through `/proc/meminfo`. Individual slab
caches under `/proc/slabinfo` and some user/system PIDs require additional
access. Retain the report's visibility counts rather than assuming missing
PSS is zero. System services, application trees and cgroups overlap and
must not be added together.
