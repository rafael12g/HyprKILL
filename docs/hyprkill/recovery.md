# Ultralight recovery

Back up the active overlay before installing. From the checkout, inspect
`./install-hyprkill.sh update --dry-run --offline`, run
`./install-hyprkill.sh backup`, and stage the candidate with
`./install-hyprkill.sh update --offline`. The update can be verified without
signing out. The existing overlay links and wallpaper remain managed by
the theme transaction.

Return to the recorded profile with `hyprkill optimize restore`.
For a direct profile switch, choose the original profile with
`hyprkill power set`. If a manual change conflicts with the journal,
inspect `hyprkill optimize status` before changing anything else.

From a TTY, restore the overlay with
`./install-hyprkill.sh restore --list --offline`,
`./install-hyprkill.sh restore --dry-run --offline`, then
`./install-hyprkill.sh restore --offline`. To restore a named snapshot,
use `restore --snapshot NAME --offline`.

Use `hyprkill gpu restore --apply` to remove only a block installed by
the HyprKILL GPU command. A pre-existing personal `AQ_DRM_DEVICES` export
is separate. Recover it from its saved copy if you edit it manually.
Restore browser preferences with `hyprkill browser restore` for the same
data directory, with its browser closed. Use DNF history only for an
explicitly approved package transaction. No recovery procedure requires
disabling SELinux, the firewall or an application sandbox.
