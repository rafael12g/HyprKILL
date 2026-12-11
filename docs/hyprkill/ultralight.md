# Project Ultralight

Ultralight adds a fourth power profile to the Fedora overlay. It keeps
Inferno Premium, the user's desktop layout and wallpaper, and the previous
profiles. On an internal display with an advertised 60 Hz mode, it selects
that mode and maps to the Fedora power-saver policy. It keeps ECO's opaque
composition and reduced effects. Waybar keeps its existing controls, native
sensors and notification subscription. CPU, memory, temperature, battery
and network sampling back off further. There is no new background service.

The profile does not select GPUs, edit browser preferences, change the
brightness, or alter the installed service set. Those decisions depend on
hardware topology, battery conditions and which applications are in use.
Brightness remains adjustable from the existing quick controls. The
automatic AC rule leaves an explicitly selected Ultralight profile in place.

```bash
hyprkill optimize audit --output audit.json
hyprkill optimize plan
hyprkill optimize explain desktop-profile
hyprkill optimize apply desktop-profile
hyprkill optimize verify
hyprkill optimize restore
```

The desktop operation has a private journal and reads back the system
profile. Restore returns to the saved desktop profile and refuses to
overwrite an intervening manual switch to an unrelated profile. Apply and
restore leave applications open. GPU routing, package transactions and
browser preference changes use their existing dedicated commands. Review
the individual candidate with `optimize explain ID` first.

The Performance tab displays sampled process and application PSS, kernel
slab, swap, zram, CPU idle-state entry deltas, and links to the optimization
plan and saved benchmark comparison. Sampling stays scoped to the visible
panel. CPU idle-state entries measure transitions into idle states and
cannot identify which process caused a wakeup.

[System audit](system-audit.md) · [Memory budget](memory-budget.md) ·
[Brave](browser-optimization.md) · [Codex](codex-optimization.md) · [GPU](gpu-management.md) ·
[Benchmark protocol](benchmark-protocol.md) · [Results](benchmark-results.md) · [Recovery](recovery.md)
