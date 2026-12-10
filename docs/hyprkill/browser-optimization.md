# Brave optimization

`hyprkill browser audit` shows relevant preferences and the Brave diagnostic
pages. For the Fedora RPM layout, the command checks that the installed
Brave executable contains the preference keys before automatic editing.
Other layouts can use Brave's own Performance settings page.

| Command | Memory Saver |
|---|---|
| `hyprkill browser optimize eco` | Enabled, aggressive discard |
| `hyprkill browser optimize balanced` | Enabled, medium discard |
| `hyprkill browser optimize performance` | Disabled |

The commands preview. Fully quit Brave before passing `--apply`. Use
`--disable-background` with `--apply` if you want to stop extension and app
background activity after closing Brave. Current tabs, bookmarks, profiles,
extensions, exceptions, acceleration and security settings are preserved.
The tool journals just the changed preferences under the HyprKILL state
directory. `hyprkill browser restore --apply` restores those keys with
Brave closed. If you edited the same keys later, review the conflicting
preferences before restoration.

In Brave, confirm Memory Saver at `brave://settings/performance`, observe
inactive tabs at `brave://discards` and rank extension memory/CPU using its
task manager (Shift+Esc). For video, check the selected adapter and decoder
availability at `brave://gpu`, then play the chosen 1080p clip and inspect
the actual decoder at `brave://media-internals`. Compare CPU and battery
energy at identical playback conditions. On Mesa hybrids, run the GPU
audit with and without a per-application offload request to see which GPU
the browser opens. The launcher leaves the system's normal integrated-GPU
choice available.

[Brave Memory and Energy Saver](https://support.brave.app/hc/en-us/articles/13383683902733-How-do-I-use-the-Memory-and-Energy-Saver-features-in-Brave) ·
[Chromium Memory Saver preference definitions](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/components/performance_manager/public/user_tuning/prefs.h)
