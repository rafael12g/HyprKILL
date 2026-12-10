# HyprKILL architecture

HyprKILL derives from Hyprixe Fedora at `b9d7d0219d4bbcc134a5c80ff46451cd64727a48`.
The original checkout stays available. HyprKILL uses the Fedora deployment
journal, the native Hyprixe programs and the shared Wallust transaction.
The overlay changes presentation files whose installed content matches its
deployment history. Personal settings remain separate.

`common/hyprkill/design` is the canonical colour and geometry source.
The theme engine publishes generated fragments to a separate XDG generation
and keeps theme state outside the disposable cache. GTK/Qt application profiles
and the optional SDDM theme have explicit activation paths.

Configuration loading order is Hyprixe defaults, HyprKILL presentation/power
policy and user Lua overrides. Only advertised built-in panel modes are
eligible for automatic refresh-rate changes. External display projection is
handled by the existing Hyprixe helper.

Validation proceeds through isolated source checks, deployment and rollback in
a temporary HOME, native parser checks, then user-session activation and
measurement on Fedora. SDDM preview precedes its independent activation.
