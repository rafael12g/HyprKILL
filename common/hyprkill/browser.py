"""Opt-in Brave performance preferences and per-setting recovery."""

import json
import mmap
import os
from pathlib import Path

from engine import atomic
from hyprixe_i18n import _
from metrics import read
from power import locked, state_root

MEMORY = 'performance_tuning.high_efficiency_mode.state'
AGGRESSIVENESS = 'performance_tuning.high_efficiency_mode.aggressiveness'
BACKGROUND = 'background_mode.enabled'
ACCELERATION = 'hardware_acceleration_mode.enabled'
PROFILES = {'eco': {MEMORY: 2, AGGRESSIVENESS: 2}, 'balanced': {MEMORY: 2, AGGRESSIVENESS: 1},
            'performance': {MEMORY: 0}}


def setting(document, key):
    value = document
    for part in key.split('.'):
        if not isinstance(value, dict) or part not in value:
            return {'present': False}
        value = value[part]
    return {'present': True, 'value': value}


def set_setting(document, key, value):
    path = key.split('.')
    target = document
    for part in path[:-1]:
        target = target.setdefault(part, {})
        if not isinstance(target, dict):
            raise ValueError(key)
    if value['present']:
        target[path[-1]] = value['value']
    else:
        target.pop(path[-1], None)


def safe(path):
    if path.resolve() != path or (path.exists() and path.stat().st_uid != os.getuid()):
        raise ValueError(str(path))


def assert_closed(root, proc=Path('/proc')):
    if os.path.lexists(root / 'SingletonLock') or any(
        pid.name.isdecimal() and (read(pid / 'comm') or '').startswith('brave')
        for pid in proc.iterdir()
    ):
        raise ValueError(_('Close Brave completely before changing preferences.'))


def supported(binary, keys):
    with binary.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return all(data.find(key.encode()) != -1 for key in keys)


def change(root, journal, changes=None):
    state = root / 'Local State'
    safe(state)
    safe(journal)
    assert_closed(root)
    document = json.loads(state.read_text())
    backup = json.loads(journal.read_text()) if journal.exists() else {}
    if backup and backup['path'] != str(state):
        raise ValueError(str(journal))
    entries = backup.get('entries', {})
    if changes is None:
        conflicts = [key for key, data in entries.items()
                     if setting(document, key) not in (data['applied'], data['before'])]
        if conflicts:
            raise ValueError(_('Brave preferences changed after optimization.') + ' ' + ', '.join(conflicts))
        for key, data in entries.items():
            set_setting(document, key, data['before'])
    else:
        for key, value in changes.items():
            previous = setting(document, key)
            if key in entries and previous not in (entries[key]['before'], entries[key]['applied']):
                raise ValueError(_('Brave preferences changed after optimization.') + ' ' + key)
            applied = {'present': True, 'value': value}
            entries[key] = {'before': entries.get(key, {}).get('before', previous), 'applied': applied}
            set_setting(document, key, applied)
        atomic(journal, json.dumps({'path': str(state), 'entries': entries}))
    assert_closed(root)
    if entries:
        atomic(state, json.dumps(document, ensure_ascii=False))
    if changes is None:
        journal.unlink(missing_ok=True)


def register(parser):
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('audit')
    optimize = actions.add_parser('optimize')
    optimize.add_argument('profile', choices=PROFILES, default='balanced', nargs='?')
    optimize.add_argument('--disable-background', action='store_true')
    optimize.add_argument('--apply', action='store_true')
    actions.add_parser('restore').add_argument('--apply', action='store_true')


def run(args):
    root = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'BraveSoftware/Brave-Browser'
    state = root / 'Local State'
    safe(state)
    journal = state_root() / 'brave-local-state.json'
    changes = dict(PROFILES[args.profile]) if args.action == 'optimize' else None
    if args.action == 'optimize' and args.disable_background:
        changes[BACKGROUND] = False
    if getattr(args, 'apply', False):
        binary = Path('/opt/brave.com/brave/brave')
        if changes and not supported(binary, changes):
            raise ValueError(_('The installed Brave build could not be verified.'))
        with locked():
            change(root, journal, changes)
    document = json.loads(state.read_text())
    print(json.dumps({'current': {key: setting(document, key) for key in
                                 (MEMORY, AGGRESSIVENESS, BACKGROUND, ACCELERATION)},
                      'requested': changes, 'restore_available': journal.is_file(),
                      'diagnostics': ['brave://settings/performance', 'brave://gpu',
                                      'brave://media-internals', 'brave://discards', 'Shift+Esc']}, indent=2))
