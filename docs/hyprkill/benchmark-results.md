# Ultralight benchmark results

## Live screening and workload limits

Two 300-second windows sampled system RAM every 5 s in the existing Fedora
session, starting in ECO. Brave and Codex were already open. The browser tabs, background
work and user application activity were uncontrolled. The only intentional
host intervention between windows was ending two Weston processes and ten
wsdd children proven to belong to completed Inferno preview sessions.
All 12 exited. Their combined PSS just before termination was 260.08 MiB.

| Metric | Before | After | Observed change | Objective | Validated |
| --- | ---: | ---: | ---: | --- | --- |
| System RAM, median | 5,011.41 MiB | 4,926.87 MiB | −84.54 MiB | Informational | Screening only |
| System RAM, p95 | 5,587.83 MiB | 5,192.57 MiB | −395.26 MiB | Informational | Screening only |
| System RAM, observed peak | 5,791.00 MiB | 5,209.71 MiB | −581.29 MiB | ≤2,048 MiB in C | No |
| Swap, peak | 0 MiB | 0 MiB | 0 MiB | No shift into swap | In these windows |
| Mean CPU | 8.05% | 5.20% | −2.85 percentage points | <0.5% for stabilized idle | No |
| Arc runtime suspended time | 0 ms in the 5 s baseline | 16,865 ms in the 30 s trial | Runtime suspend observed | Suspend when unused | Yes, brief trial |
| Battery power | — | — | — | 5–8 W idle, 7–10 W browsing | No discharging window |
| Tab reactivation and terminal response | — | — | — | No material regression | No |

The measurement indicates 3,161.71 MiB above the target at the peak of
this *screening* workload. The remaining gap for official test C is
unknown. Do not equate the vanished PSS with the system RAM difference.
Other processes and reclaimable memory changed across the windows.
The after window started in ECO. The desktop settings file changed to
Balanced at 08:47:47 local time, about 49 seconds before the end of that
window. The CPU and RAM deltas cannot isolate the preview cleanup. The
collector now records the desktop profile at every sample and rejects
profile-changing windows for official comparison. No production saving is
claimed from the new intervals, browser settings or agent limits.

## Largest visible process families

Separate live snapshot after the screening. Background test processes
could affect this snapshot. PSS is grouped by executable when recognized
and then by process name. The raw local audit also contains each of the
largest 30 readable PIDs, RSS, USS, SwapPss, fault counts and cgroup paths.

| Family | Visible PSS |
| --- | ---: |
| Brave | 1,693.83 MiB |
| Codex executables | 520.39 MiB |
| wordcraft | 340.40 MiB |
| artcraft-launch | 121.34 MiB |
| Hyprland | 115.36 MiB |
| mysqld | 84.25 MiB |
| node | 59.97 MiB |
| Kitty | 56.76 MiB |
| SwayNC | 46.31 MiB |
| kded6 | 44.09 MiB |

Codex child trees and process families overlap. The earlier baseline's
nine readable Codex tree processes totaled 655.48 MiB. Do not sum those
trees with the family totals. Some system PIDs were unreadable.

## Optimization ranking

1. Ending completed preview processes is the only quantified removal in
   this live run, at 260.08 MiB of directly attributable PSS. It is
   environment cleanup and does not change the production desktop.
2. The Arc entered D3hot repeatedly with runtime policy auto. This verifies
   a power state, while wattage savings remain unmeasured.
3. Three short paired headless Brave runs put median tree PSS at 312.33 MiB
   before and 311.17 MiB with Ultralight plus background apps disabled.
   This difference does not establish a stable saving. [Brave screening](browser-optimization.md)
4. Ultralight's polling rates and Codex concurrency tuning need comparable
   workload or energy results before ranking them by gain.
5. No package removal, kernel tuning, aggressive cache changes, XWayland
   shutdown or application termination has a justified measured benefit
   on this configuration. The GNOME Software transaction suggests disk
   savings only. XWayland still has a mapped screen-sharing bridge.

Further hardware checks include discharging-battery trials, one Codex
session inside Kitty with the five validated local tabs, real web apps,
build energy and input latency, discrete GPU offload and external output
behavior. No Noctalia or Snapdragon X comparison has been collected.

[Protocol](benchmark-protocol.md) · [Memory accounting](memory-budget.md)
