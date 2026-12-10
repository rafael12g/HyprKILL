# v0.2.0 benchmark record

The only controlled before/after improvement measured in this workspace is
the runtime of the fallback discharge helper. Before is GitHub main
`73c7eff`. The managed executor can read host memory, battery and DRM but
cannot access the real compositor socket, the full host process namespace
or the system and user buses. The battery was on AC.

| Metric | Before | After | Reduction | Conditions |
|---|---:|---:|---:|---|
| Fallback discharge, median wall time | 107.8 ms | 66.2 ms | 41.5 ms (38.5%) | Three alternating blocks of 15 launches per version, same Fedora Python, AC |
| Host memory observed | 4,510.4 MiB | 4,635.8 MiB | — | Median of three 30 s screening samples per side, host workload uncontrolled |
| Host CPU observed | 2.85% | 2.99% | — | Same screening windows, activity uncontrolled |
| Swap occupancy observed | 0 MiB | 0 MiB | — | Restricted AC samples |
| Desktop + Brave, five light tabs | — | — | — | Requires normal Hyprland session and Brave workload |
| Battery power | — | — | — | Requires discharging battery and comparable display and workload |
| Kitty latency, responsiveness and wakeups | — | — | — | Requires attached compositor and latency tracing |

Helper block medians were 109.428, 107.798 and 107.455 ms before, and
67.047, 66.249 and 65.703 ms after. The isolated fallback is relevant to
hardware without Waybar-native battery reporting. It does not measure a
change in system CPU use or Brave RAM. Overall host figures are screening
observations, not a causal A/B comparison. Neither attainability of the
2 GiB goal nor the limiting processes has been established on this session.

## Reproduction on a normal Fedora terminal

Create the five local fixtures once and use the same paths before and after.
Dispatch, Inventory, Field Notes, Manual and Schedule are static HTML files
containing a heading and 20 text entries each. They have no scripts, fonts,
media or network requests. Start Brave with the five URLs printed below and
use the same browser profile and tab selection for both recordings.

```bash
hyprkill benchmark browser --fixtures "$HOME/hyprkill-benchmark-pages"
pages=()
while IFS= read -r url; do pages+=(--page "$url"); done < <(
  hyprkill benchmark browser --fixtures "$HOME/hyprkill-benchmark-pages"
)
hyprkill benchmark browser --scenario brave-five-light "${pages[@]}" \
  --condition 'LOQ, 60Hz, 50%, Wi-Fi, fixed Brave profile' --output ./five-tabs
hyprkill benchmark compare ./before/result.json ./after/result.json
```

The benchmark records the workload you actually open. It does not launch
the browser or create a synthetic web-app score. For realistic apps, use
`--scenario brave-web-apps` and record identifiable, shareable URLs with
`--page`, fixed accounts and content where relevant, and the same interaction
sequence in each run. Run five tabs and realistic apps as separate results.
Repeat the one-tab scenario with `--scenario brave-one-light`.

`idle` records memory, PSS and CPU in any of the named workloads. Open Kitty,
Brave and Codex, a 1080p clip, or Dolphin before starting the corresponding
scenario. Use the same source, command and job count for compilations.
`startup` also captures systemd time when accessible. Record full boots in
distinct runs and preserve their boot IDs. For profile transitions, external
displays and suspend/resume, record the workload, event timing and settings
as separate series. End-to-end event latency requires separate timing or
session traces.

Run `energy` for at least 300 seconds per series, three times after adequate
stabilization. Keep screen brightness/refresh, networking, battery charge
range, applications and workload fixed. Three consecutive windows capture
variation; for independent repeats, run each window after restarting the
specified workload. The sampler uses battery energy loss over monotonic
elapsed time, records instantaneous readings separately and invalidates a
series if sampled battery state or backlight changes, display information
is unavailable, or positive energy loss is absent. Record any transient
changes the sampler may miss.

System used memory is MemTotal minus MemAvailable. PSS and swap PSS are
per-process measurements with explicit visibility counts. Swap occupancy
and zram compressed versus physically allocated bytes remain separate in the
JSON. Exports include raw JSON, CSV summaries, and escaped static HTML.
