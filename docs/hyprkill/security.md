# Security and recovery

HyprKILL keeps Fedora security updates, SELinux enforcing, the firewall,
logs, kernel protections and Brave security controls. The desktop overlay
runs as the user. Package installation and optional DNF maintenance use
their own interactive privilege escalation. Remove plans are produced with
DNF5's transaction store, checked against an explicit allowlist, and replayed
without a global autoremove. Software availability can affect package undo.

Keep a TTY available. From an ordinary user login:

```bash
~/.local/bin/hyprkill gpu restore --apply
~/.local/bin/hyprkill browser restore --apply
./install-hyprkill.sh restore --list --offline
./install-hyprkill.sh restore --offline --dry-run
./install-hyprkill.sh restore --offline
```

Only run the browser restore if a browser optimization was applied. It needs
Brave fully closed. Use the same repository checkout or extracted archive
from which the desktop was installed. Both the installer and the backup
journal check target paths. Review the dry run and preserve personal changes
before replay. `./install-hyprkill.sh uninstall --offline` replays desktop
overlay journals and leaves the separate Hyprixe installation available.

Benchmark JSON can include process names, cgroups and the exact URL values
supplied. Default result directories are private. Review diagnostics and
remove account-specific information before sharing reports. Brave profile
backups and system audit snapshots belong outside Git.
