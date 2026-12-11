# Official 2 GiB Challenge protocol

Use the same boot/session policy, versions, browser profile, screen mode,
brightness, radios, applications, and sample interval on both sides.
Record the profile and exact settings varied. Run each important scenario
three times with at least five minutes of settling and five minutes of
measurement, with samples no more than five seconds apart. Keep captures
private until reviewing local paths and identifying information.

| Test | Workload |
| --- | --- |
| A | Complete HyprKILL session with user applications closed |
| B | Brave with the five generated local pages |
| C | B plus one Codex CLI ready in a Kitty terminal |
| D | C while Codex performs the same versioned repository analysis |
| E | Brave with five representative web apps and Codex ready |
| F | Brave and Codex during the same build command, source revision and job count |
| G | A, C and E on battery, at 60 Hz and fixed brightness/network conditions |

Generate the canonical fixture files once. Open them in a disposable Brave
profile using its normal sandbox and Wayland. The debugging socket below is
loopback-only and serves tab-list verification for this test profile. Keep
the default secure browser configuration and avoid exposing the socket to
other machines. Close the disposable browser when the trial is finished.

```bash
test_root=$(mktemp -d)
mapfile -t urls < <(hyprkill benchmark browser --fixtures "$test_root/pages")
brave-browser --user-data-dir="$test_root/browser" --remote-debugging-address=127.0.0.1 \
  --remote-debugging-port=9222 "${urls[@]}" &
brave_pid=$!
page_args=()
for url in "${urls[@]}"; do page_args+=(--page "$url"); done
# In another Kitty terminal start Codex and identify its interactive PID.
hyprkill benchmark challenge --scenario C "${page_args[@]}" \
  --brave-pid "$brave_pid" --brave-devtools-port 9222 --codex-pid "$codex_pid" \
  --condition '60 Hz, fixed brightness, fixed network and isolated browser profile' \
  --output "$test_root/test-C"
```

Before and after each window, inspect all five tabs and actually reactivate
each through the browser UI. Record elapsed time to a usable page and verify
the content. The collector checks the canonical files, the real Brave
window, the exact tab URL list, and liveness of the Brave and Kitty-attached
Codex PIDs. A tab title and URL cannot prove click responsiveness or confirm
Codex has connected. The operator must record those checks, plus any other
foreground processes and activity. A no-swap-growth check is intentionally
conservative. Each run publishes raw JSON, CSV and static HTML.
The test C result states whether the observed peak fits the limit when
three observed series qualify. It does not bound peaks between samples.

Use `benchmark idle` with the same sampler during launch for launch peaks.
For D, reuse a fixed checkout and prompt, such as asking Codex to read the
README and search all power-setting call sites before summarizing them.
Record start and completion times. For F, save the build time, job count,
exit code and log. Both workloads need operator evidence of actual activity.

Test E uses explicit HTTPS URLs for GitHub, technical documentation,
Wikipedia, ChatGPT and a search page. Record account state and interactions.
Brave's regular profile can be assessed with a screening series and
operator tab verification. Do not enable debugging on the regular profile.
Test G uses `benchmark energy` with `--scenario idle`, `brave-codex` or
`brave-web-apps`, and the same page and PID arguments for the browser
scenarios. Only a discharging battery with a stable display qualifies for
the energy result.

`benchmark screening` and the Linux counters work on x86-64 and ARM64
without compositor IPC. For a comparison with Noctalia, collect both sessions
on the same machine where possible. If comparing Lenovo and Snapdragon X,
record architecture, OS and kernel, screen, battery capacity, energy for
a fixed task and idle watts separately. RAM, response time and watts on
different machines do not isolate the desktop's effect.
