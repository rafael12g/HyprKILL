"""Opt-in Brave performance preferences and per-setting recovery."""

from hashlib import sha256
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
ENERGY = 'performance_tuning.battery_saver_mode.state'
BACKGROUND = 'background_mode.enabled'
ACCELERATION = 'hardware_acceleration_mode.enabled'
PROFILES = {
    'eco': {MEMORY: 2, AGGRESSIVENESS: 2},
    'balanced': {MEMORY: 2, AGGRESSIVENESS: 1},
    'performance': {MEMORY: 0},
    'ultralight': {MEMORY: 2, AGGRESSIVENESS: 2, ENERGY: 2},
}
EDITABLE = (MEMORY, AGGRESSIVENESS, ENERGY, BACKGROUND)


def setting(document, key):
    value = document
    for part in key.split('.'):
        if not isinstance(value, dict) or part not in value:
            return {'present': False}
        value = value[part]
    return {'present': True, 'value': value}


def set_setting(document, key, value, created=None):
    path = key.split('.')
    target = document
    for index, part in enumerate(path[:-1]):
        if part not in target:
            if not value['present']:
                return
            target[part] = {}
            if created is not None:
                created.add('.'.join(path[:index + 1]))
        target = target[part]
        if not isinstance(target, dict):
            raise ValueError(key)
    if value['present']:
        target[path[-1]] = value['value']
    else:
        target.pop(path[-1], None)


def safe(path):
    if path.resolve() != path or (path.exists() and path.stat().st_uid != os.getuid()):
        raise ValueError(str(path))


def assert_closed(root, proc=Path('/proc'), *, isolated=False):
    if os.path.lexists(root / 'SingletonLock') or (not isolated and any(
        pid.name.isdecimal() and (read(pid / 'comm') or '').startswith('brave')
        for pid in proc.iterdir()
    )):
        raise ValueError(_('Close Brave completely before changing preferences.'))


def supported(binary, keys):
    try:
        with binary.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
            return all(data.find(key.encode() + b'\0') != -1 for key in keys)
    except (OSError, ValueError):
        return False


def change(root, journal, changes=None, *, isolated=False):
    state = root / 'Local State'
    safe(state)
    safe(journal)
    assert_closed(root, isolated=isolated)
    original = state.read_text()
    document = json.loads(original)
    backup = json.loads(journal.read_text()) if journal.exists() else {}
    if backup and backup['path'] != str(state):
        raise ValueError(str(journal))
    entries = backup.get('entries', {})
    created = set(backup.get('created', []))
    containers = {key.rsplit('.', index)[0] for key in EDITABLE for index in range(1, key.count('.') + 1)}
    if set(entries) - set(EDITABLE) or created - containers or set(changes or ()) - set(EDITABLE):
        raise ValueError(str(journal))

    conflicts = [key for key, entry in entries.items() if (changes is None or key in changes)
                 and setting(document, key) not in (entry['before'], entry['applied'], entry.get('previous'))]
    if conflicts:
        raise ValueError(_('Brave preferences changed after optimization.') + ' ' + ', '.join(conflicts))
    if changes is None:
        for key, data in entries.items():
            if setting(document, key) != data['before']:
                set_setting(document, key, data['before'])
        for key in sorted(created, reverse=True):
            if setting(document, key) == {'present': True, 'value': {}}:
                set_setting(document, key, {'present': False})
    else:
        for key, value in changes.items():
            previous = setting(document, key)
            applied = {'present': True, 'value': value}
            if previous == applied and key not in entries:
                continue
            before = entries.get(key, {}).get('before', previous)
            entries[key] = {'before': before, 'applied': applied}
            if previous not in (before, applied):
                # Keep the old applied value recoverable if replacing Local State fails.
                entries[key]['previous'] = previous
            set_setting(document, key, applied, created)
        if entries:
            backup = {'path': str(state), 'entries': entries, 'created': sorted(created)}
            atomic(journal, json.dumps(backup))
    assert_closed(root, isolated=isolated)
    if state.read_text() != original:
        raise ValueError(_('Brave preferences changed after optimization.'))
    if document != json.loads(original):
        atomic(state, json.dumps(document, ensure_ascii=False))
    if changes is None:
        journal.unlink(missing_ok=True)
    elif any('previous' in entries[key] for key in changes.keys() & entries.keys()):
        for key in changes.keys() & entries.keys():
            entries[key].pop('previous', None)
        atomic(journal, json.dumps(backup))


def register(parser):
    actions = parser.add_subparsers(dest='action', required=True)
    audit = actions.add_parser('audit')
    optimize = actions.add_parser('optimize')
    optimize.add_argument('profile', choices=PROFILES, default='balanced', nargs='?')
    optimize.add_argument('--disable-background', action='store_true')
    optimize.add_argument('--apply', action='store_true')
    restore = actions.add_parser('restore')
    restore.add_argument('--apply', action='store_true')
    for action in (audit, optimize, restore):
        action.add_argument('--user-data-dir', type=Path, help=_('Use a separate Brave user data directory.'))


def run(args):
    default_root = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'BraveSoftware/Brave-Browser'
    root = (getattr(args, 'user_data_dir', None) or default_root).absolute()
    state = root / 'Local State'
    safe(state)
    isolated = root != default_root.absolute()
    suffix = f'-{sha256(os.fsencode(root)).hexdigest()}' if isolated else ''
    journal = state_root() / f'brave-local-state{suffix}.json'
    changes = dict(PROFILES[args.profile]) if args.action == 'optimize' else None
    if args.action == 'optimize' and args.disable_background:
        changes[BACKGROUND] = False
    if getattr(args, 'apply', False):
        binary = Path('/opt/brave.com/brave/brave')
        if changes and not supported(binary, changes):
            raise ValueError(_('The installed Brave build could not be verified.'))
        with locked():
            change(root, journal, changes, isolated=isolated)
    document = json.loads(state.read_text())
    print(json.dumps({'current': {key: setting(document, key) for key in
                                 (*EDITABLE, ACCELERATION)},
                      'requested': changes, 'restore_available': journal.is_file(),
                      'diagnostics': ['brave://settings/system', 'brave://settings/performance', 'brave://gpu',
                                      'brave://media-internals', 'brave://discards', 'Shift+Esc']}, indent=2))
