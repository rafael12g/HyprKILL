# Brave optimization

`hyprkill browser audit` shows relevant preferences and Brave diagnostic
pages. Before applying changes, HyprKILL checks for the preference keys in
the native Brave executable at `/opt/brave.com/brave/brave`. Use Brave's
settings at `brave://settings/system` for other package layouts.

| Command | Memory Saver | Energy Saver |
|---|---|---|
| `hyprkill browser optimize ultralight` | Maximum | Enabled on battery |
| `hyprkill browser optimize eco` | Maximum | Current preference |
| `hyprkill browser optimize balanced` | Balanced | Current preference |
| `hyprkill browser optimize performance` | Off | Current preference |

The commands preview by default. Fully quit the target Brave instance before
passing `--apply`. Add `--disable-background` to preview or stop extension
and app background activity after closing Brave. With maximum Memory Saver,
inactive tabs may reload when selected. Energy Saver limits background work
and can reduce video frame rates on battery. Brave uses its own discard
rules and site exceptions. HyprKILL edits only the chosen performance and
background preferences in `Local State`. [Brave Memory and Energy Saver](https://support.brave.app/hc/en-us/articles/13383683902733-How-do-I-use-the-Memory-and-Energy-Saver-features-in-Brave)

HyprKILL journals the changed preferences under its state directory.
`hyprkill browser restore --apply` restores those keys with Brave closed.
If the journal reports a conflict, review the named preference in Brave
before restoring. Check `brave://policy` if Brave manages a setting through
an organization policy.

## Try it in a separate Brave data directory

Create a fresh data directory and launch a test instance.

```bash
brave_test=$(mktemp -d)
brave-browser --user-data-dir="$brave_test" about:blank
```

Quit the test instance, then preview and apply the profile. Use the same
directory for `audit`, `optimize`, `restore` and any test launch. HyprKILL
keeps an independent restore journal for each data directory.

```bash
hyprkill browser optimize ultralight --user-data-dir "$brave_test"
hyprkill browser optimize ultralight --user-data-dir "$brave_test" --apply
brave-browser --user-data-dir="$brave_test" brave://settings/system
```

Confirm Memory Saver and Energy Saver under **Settings → System** and
observe inactive tabs at `brave://discards`. Compare CPU and memory in Brave's
task manager (`Shift+Esc`) using the same pages and idle time before and after.
For video, check the adapter and decoder availability at `brave://gpu` and
inspect the decoder used by the same clip at `brave://media-internals`.
On Mesa hybrids, run the GPU audit with and without a per-application offload
request to see which GPU Brave opens. Compare CPU and energy under identical
playback conditions.

Quit the test instance again to restore the prior preferences.

```bash
hyprkill browser restore --user-data-dir "$brave_test" --apply
```

[Chromium Memory Saver and Energy Saver preference definitions](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/components/performance_manager/public/user_tuning/prefs.h)

## Short screening on the Lenovo LOQ

Brave 159.1.101.63 loaded the same five lightweight local pages in a
disposable headless profile on AC power. Each condition had 4.5 seconds to
settle and about six seconds of sampling. PSS covers the Brave process tree.
Each value is the median of three samples for that run. CPU is expressed as
a percentage of one logical core. [Brave release v1.101.63](https://github.com/brave/brave-browser/releases/tag/v1.101.63)

| Condition | PSS, MiB in runs 1–3 | CPU in runs 1–3 |
|---|---|---|
| Default | 318.07 / 310.53 / 312.33 | 12.24% / 0.33% / 0.50% |
| Ultralight with background apps disabled | 306.58 / 311.17 / 311.32 | 5.45% / 0.50% / 0.66% |

Brave read back all requested settings in each Ultralight run. Restore
returned the original values each time. The first default run had 16 Brave
processes and the remaining runs had 14. The last two pairs had similar PSS.
Tab discarding and battery energy require longer and unplugged runs,
respectively.
