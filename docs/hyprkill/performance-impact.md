# Inferno Premium performance impact

The parent session remained on Fedora 45 with the internal display at 60 Hz
and scale 1.5. The comparison used an isolated Hyprland instance with a
1920 × 1080 virtual output at scale 1.5 and 60 Hz, an isolated HOME and D-Bus
session, the same wallpaper via awww, and ECO on both sides. The baseline
was the carried-forward efficiency checkpoint `28ea625`.

| Measurement | Before | After | Change | Method |
| --- | ---: | ---: | ---: | --- |
| Hyprland + Waybar + SwayNC PSS | 126.27 MiB | 127.78 MiB | +1.51 MiB | Median of three 8 s samples, settings closed |
| Control centre PSS | 44.39 MiB | 46.35 MiB | +1.95 MiB | One sample, approximately two seconds after opening |
| Rofi layer mapped | 130.8 ms | 127.4 ms | −3.4 ms | Median of three warm launches, sampled through compositor IPC |
| Kitty client mapped | 248.1 ms | 241.0 ms | −7.1 ms | Median of three warm launches, running a fixed command |
| System used RAM observed | 4,396.09 MiB | 4,699.42 MiB | +303.33 MiB | Host-wide MemTotal − MemAvailable, other work active |
| System CPU observed | 2.22% | 13.90% | +11.68 percentage points | Host-wide counters, verification work overlapped the after run |
| Host context switches observed | 23,993 | 48,091 | +24,098 | Per 8 s window, affected by the same verification work |

The sampled graphics processes and open control centre increased by about
3.5 MiB combined. The launch figures include the IPC observation interval
and cannot establish a change in rendered frame latency. In an earlier
three-window run without the full test suite active, median host CPU was
2.32% before and 2.24% after. Host memory, CPU and scheduler counters remain
sensitive to background applications.

Inferno adds no always-running service. Quick controls and the GTK settings
window exit when closed. Overview and Performance sampling runs only on
their visible pages. The existing ECO telemetry intervals and native sensor
selection are retained.

The machine was on AC. Battery watts, per-process wakeups, end-to-end input
latency and the controlled five-tab Brave target still require a dedicated
reference run. The nested compositor adds its own measured process and runs
alongside the current desktop, so its system-wide RAM figure is unsuitable
for the 2 GiB acceptance target.
