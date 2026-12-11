# Hybrid GPU management

`hyprkill gpu status` reports DRM card and render nodes, PCI addresses,
drivers, connectors and Linux runtime PM counters. `hyprkill gpu audit`
adds readable device handles and DRM engine counters per PID. An open
device handle identifies a client with access to a GPU. Rendering attribution
requires measuring the change in engine counters during a workload, for
example for Hyprland or Brave's GPU process. Access to other users' process
descriptors depends on Linux permissions.

`runtime_control: auto` permits runtime suspension. `runtime_status: suspended`
observes that state. Compare `suspended_ms` across samples. On the reference
boot, the Arc was configured as `on` and reported `active`, with no elapsed
suspension. The UHD owned the internal eDP. Another boot can renumber cards.
Keep Fedora and the driver responsible for PCI runtime policy.

- `hyprkill gpu eco` previews an integrated-panel-only compositor selection.
  It requires a detected, active internal panel and no connected or active
  output on another detected card. `--apply` stages it for a future UWSM
  session. The startup helper rechecks cabling and resolves the PCI address to
  the current DRM node. A failed check leaves Aquamarine's normal discovery
  available. Existing personal `AQ_DRM_DEVICES` assignments are preserved
  and block the managed ECO configuration.
- `hyprkill gpu hybrid --apply`, `hyprkill gpu performance --apply` and
  `hyprkill gpu restore --apply` remove HyprKILL's managed selection.
  Hybrid and Performance both expose the GPUs to normal enumeration.
- `hyprkill gpu offload 0000:03:00.0 -- application` uses Mesa's per-process
  PCI selector for supported Intel, AMD and Nouveau devices. A running
  application's single-instance launcher may forward to its original
  process. Proprietary NVIDIA selection requires driver-specific validation.

Test with the display cables you intend to use. If you connect a secondary
GPU display later, return to Hybrid before the next login. In a TTY, run
`~/.local/bin/hyprkill gpu restore --apply` to remove the generated block.
The current compositor is never restarted by these commands. On rollback
from the repository, remove only the marked HyprKILL selection block in
`~/.config/uwsm/env-hyprland` if the command is no longer installed.

[UWSM environment setup](https://wiki.hypr.land/useful-utilities/uwsm/)

## Ultralight observations

The LOQ panel was on the Intel UHD at `0000:00:02.0`. The existing personal
UWSM export already resolved to that card in the live Hyprland environment.
The Arc A530M was on `0000:03:00.0` with its connectors disabled and its
runtime policy `on`. The initial fd audit found Arc clients in the browser,
SwayNC, another foreground app and an isolated preview renderer. The latter
was removed with the other completed preview jobs.

DRM fdinfo now collects client IDs, engine/cycle counters and any
driver-provided resident, shared and total fields. One DRM client can have
multiple FDs. Its counters should not be summed repeatedly. PCI function
reports include neighboring functions and expose runtime policy, status
and the current power state where available.

An authorized trial temporarily set Arc `power/control` to `auto` without
closing applications or changing compositor routing. The device was active
in D0 throughout the 5 s `on` baseline. Over approximately 30 s in `auto`
it accrued 16,865 ms suspended, reached D3hot, and resumed to D0 during
activity. The final record confirmed `on` and D0 after restoring the
original setting. BAT1 was not discharging. This validates runtime suspend
and resume in the observed workload. It does not establish a wattage
saving or behavior with an external screen connected.

[Hyprland multi-GPU and UWSM settings](https://wiki.hypr.land/0.57.0/useful-utilities/uwsm/) ·
[Aquamarine environment variables](https://github.com/hyprwm/aquamarine/blob/main/docs/env.md)
