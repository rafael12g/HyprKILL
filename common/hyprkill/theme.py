"""HyprKILL theme transactions using the Hyprixe publication engine."""

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
RESOURCES = ROOT / 'theme-engine'
if not RESOURCES.is_dir():
    RESOURCES = ROOT.parent / 'theme'
sys.path.insert(0, str(RESOURCES))
from design import Design, legible
from engine import Engine, FILES, sha
from hyprixe_i18n import _


class Theme(Engine):
    def __init__(self):
        super().__init__(RESOURCES, namespace='hyprkill')
        self.design = Design()
        self.default_path = ROOT / 'wallpapers/07-duel-1080.jpg'
        self.bundled_wallpaper = None

    def fingerprint(self):
        sources = [path for path in sorted(self.design.root.iterdir()) if path.is_file()]
        if self.design.preferences.is_file():
            sources.append(self.design.preferences)
        return super().fingerprint() + ''.join(sha(path) for path in sources)

    def palette_for(self, variant):
        return self.design.palette(variant)

    def wallpaper_palette(self, raw):
        return self.design.dynamic(super().wallpaper_palette(raw))

    def customize(self, palette, saved):
        if saved.get('accent'):
            accent = legible(saved['accent'], palette)
            palette = dict(palette, accent=accent, blood=saved['accent'], border_focus=accent)
        return palette

    def render_generation(self, palette):
        return {name: self.design.render(self.design.root / name, palette) for name in FILES}

    def validate_generation_palette(self, palette):
        self.design.validate(palette)

    def sync_login_theme(self, wallpaper, digest):
        # The optional HyprKILL greeter uses its own static package.
        pass

    def select(self, *, variant=None, wallpaper=None, default=False, restore=False, offline=False, accent=False):
        active = bool(os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')) and not offline
        return self.transact(wallpaper, variant=variant, strict=True,
                             accent=None if default else accent,
                             enabled=(variant == 'dynamic') if variant else None,
                             use_default=default, restore=restore,
                             apply=active and (wallpaper is not None or default or restore),
                             reload=active, reapply=wallpaper is not None or default)


def legacy(args):
    """Keep the original wallpaper selector and UWSM startup commands working."""
    action = args[0] if args else ''
    theme = Theme()
    if action == 'apply' and len(args) == 2:
        theme.select(wallpaper=Path(args[1]))
    elif action == 'default' and len(args) == 1:
        theme.select(variant='inferno', default=True)
    elif action in ('enable', 'disable') and len(args) == 1:
        theme.select(variant='dynamic' if action == 'enable' else 'inferno')
    elif action in ('init', 'restore', 'refresh') and len(args) == 1:
        theme.select(restore=action != 'init', offline=action == 'init')
    elif action == 'status' and len(args) == 1:
        print(theme.load_state() or {})
    else:
        raise ValueError(_('Invalid arguments'))


if __name__ == '__main__':
    try:
        legacy(sys.argv[1:])
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
