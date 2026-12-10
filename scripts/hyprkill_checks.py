"""Resolve the Fedora overlay contract for the shared live checks."""

import json
from pathlib import Path
import sys


def data_root(home, environ):
    return Path(environ.get('XDG_DATA_HOME', home / '.local/share'))


def selected(home, environ):
    return (data_root(home, environ) / 'hyprkill/install.json').is_file()


def overlay_payload(root, home, environ):
    directory = root / 'profiles/fedora/install'
    sys.path.insert(0, str(directory))
    try:
        from hyprkill_deploy import content
        paths = {key: Path(environ.get('XDG_' + key.upper() + '_HOME', home / suffix))
                 for key, suffix in (('data', '.local/share'), ('config', '.config'),
                                     ('state', '.local/state'), ('cache', '.cache'))}
        return content(home, paths)[0]
    finally:
        sys.path.remove(str(directory))


def overlay_entry(root, home, config, environ):
    if not selected(home, environ):
        return None
    return overlay_payload(root, home, environ)[config / 'hypr/hyprland.lua'][0]


def expected_blur(home, environ):
    if not selected(home, environ):
        return True
    state = Path(environ.get('XDG_STATE_HOME', home / '.local/state'))
    path = state / 'hyprkill/desktop.lua'
    if not path.is_file():
        return False
    with path.open() as stream:
        prefs = json.loads(stream.readline().removeprefix('-- '))
    return (prefs['profile'] == 'performance' and prefs.get('animations', True)
            and prefs.get('effects', 'cinematic') == 'cinematic' and prefs.get('opacity', 1) < 1)
