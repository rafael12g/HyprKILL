"""Inspect optimization candidates and apply a reversible desktop profile."""

import fcntl
import json
import os
from pathlib import Path
import subprocess

from hyprixe_i18n import _
from engine import atomic
from metrics import cpu_details, memory_audit, read
from power import PROFILES, read_settings, reconfigure, state_root, system_profile

# Stable IDs and command arguments, suitable for consumption by the control panel.
REGISTRY = {
    'desktop-profile': {
        'category': 'system', 'risk': 'low', 'requires': ('Hyprland', 'PowerProfiles'),
        'gain': 'unmeasured', 'activation': 'live', 'target': 'ultralight',
        'apply': ('power', 'set', 'ultralight'), 'verify': ('power', 'status'),
        'restore': ('optimize', 'restore'),
    },
    'memory-accounting': {
        'category': 'memory', 'risk': 'read-only', 'requires': ('procfs',),
        'gain': 'measurement', 'activation': 'audit', 'verify': ('optimize', 'memory'),
    },
    'cpu-policy': {
        'category': 'cpu', 'risk': 'read-only', 'requires': ('sysfs',),
        'gain': 'unmeasured', 'activation': 'audit', 'verify': ('optimize', 'cpu'),
    },
    'integrated-compositor': {
        'category': 'gpu', 'risk': 'display-routing', 'requires': ('UWSM', 'Aquamarine', 'DRM'),
        'gain': 'unmeasured', 'activation': 'next-session', 'plan': ('gpu', 'eco'),
        'apply': ('gpu', 'eco', '--apply'), 'verify': ('gpu', 'audit'),
        'restore': ('gpu', 'restore', '--apply'),
    },
    'browser-profile': {
        'category': 'browser', 'risk': 'profile-preferences', 'requires': ('Brave',),
        'gain': 'unmeasured', 'activation': 'next-browser-start', 'plan': ('browser', 'audit'),
        'apply': ('browser', 'optimize', 'ultralight'), 'restore': ('browser', 'restore'),
    },
    'codex-concurrency': {
        'category': 'codex', 'risk': 'read-only', 'requires': ('procfs',),
        'gain': 'unmeasured', 'activation': 'audit', 'verify': ('optimize', 'codex'),
    },
    'optional-desktop-packages': {
        'category': 'services', 'risk': 'package-transaction', 'requires': ('Fedora', 'DNF5'),
        'gain': 'unmeasured', 'activation': 'separate-confirmation', 'plan': ('cleanup', 'plan'),
        'verify': ('cleanup', 'audit'), 'restore': ('cleanup', 'restore'),
    },
    'startup-inventory': {
        'category': 'startup', 'risk': 'read-only', 'requires': ('systemd',),
        'gain': 'measurement', 'activation': 'audit', 'verify': ('optimize', 'startup'),
    },
    'peripheral-runtime': {
        'category': 'devices', 'risk': 'read-only', 'requires': ('sysfs',),
        'gain': 'measurement', 'activation': 'audit', 'verify': ('optimize', 'devices'),
    },
}
CATEGORIES = tuple(row['category'] for row in REGISTRY.values())


def inspection(*argv):
    try:
        return subprocess.check_output(argv, timeout=8, text=True, stderr=subprocess.DEVNULL).splitlines()
    except (OSError, subprocess.SubprocessError):
        return None


def startup():
    data = {}
    for scope, flag in (('system', ()), ('user', ('--user',))):
        base = ('systemctl', *flag, '--no-pager', '--plain', '--no-legend')
        units = 'service,timer,socket'
        data[scope] = {
            'units': inspection(*base, 'list-units', '--all', '--type=' + units),
            'unit_files': inspection(*base, 'list-unit-files', '--type=' + units),
        }
    config = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    data['autostart_files'] = {scope: sorted(path.name for path in directory.glob('*.desktop'))
                               for scope, directory in (('system', Path('/etc/xdg/autostart')),
                                                        ('user', config / 'autostart'))}
    data['activation_files'] = {scope: sorted(path.name for path in directory.glob('*.service'))
                                for scope, directory in (('system', Path('/usr/share/dbus-1/system-services')),
                                                         ('session', Path('/usr/share/dbus-1/services')))}
    return data


def devices():
    classes = ('backlight', 'net', 'bluetooth', 'nvme', 'power_supply')
    result = {}
    for category in classes:
        values = {}
        for node in sorted((Path('/sys/class') / category).glob('*')):
            directory = node / 'device/power'
            record = {key: read(directory / key) for key in ('control', 'runtime_status', 'runtime_suspended_time')}
            if category == 'backlight':
                for key in ('actual_brightness', 'max_brightness'):
                    record[key] = read(node / key)
            values[node.name] = record
        result[category] = values
    return result


def inspect(category, args=None, memory=None):
    if category == 'memory':
        return memory_audit() if memory is None else memory
    if category == 'cpu':
        return cpu_details()
    if category == 'gpu':
        from gpu import report
        return report(audit=True)
    if category == 'codex':
        from codex_audit import attribute_processes, audit_config
        data = memory_audit() if memory is None else memory
        pids = getattr(args, 'pid', [])
        return {'config': audit_config(getattr(args, 'config', None)),
                'process_tree': attribute_processes(data['processes'] + data['unreadable_processes'], pids)}
    if category == 'services':
        from cleanup import audit, rpm_inventory
        if not Path('/usr/bin/rpm').is_file():
            return None
        return audit(rpm_inventory())
    if category == 'startup':
        return startup()
    if category == 'devices':
        return devices()
    if category == 'browser':
        from browser import PROFILES as BROWSER_PROFILES
        import shutil
        binary = shutil.which('brave-browser') or shutil.which('brave-browser-stable')
        return {'version': inspection(binary, '--version') if binary else None,
                'profiles': sorted(BROWSER_PROFILES)}
    return {'desktop': read_settings(), 'system_power_profile': system_profile(),
            'os_release': read(Path('/etc/os-release'))}


def status(path):
    if path.is_symlink():
        raise ValueError(_('Invalid arguments'))
    content = read(path)
    if content is None and not path.exists():
        return None
    journal = json.loads(content or 'null')
    if (not isinstance(journal, dict) or set(journal) != {'before', 'target'}
            or journal['target'] != 'ultralight' or journal['before'] not in PROFILES):
        raise ValueError(_('Invalid arguments'))
    return journal


def change(action, root=None):
    root = state_root() if root is None else root
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    journal = root / 'optimizer.json'
    fd = os.open(root / 'optimizer.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        saved = status(journal)
        profile = read_settings()['profile']
        if action == 'apply':
            if saved is not None and profile not in (saved['target'], saved['before']):
                raise ValueError(_('Invalid arguments'))
            if profile == 'ultralight':
                return {'desktop_profile': profile, 'journal': saved}
            saved = saved or dict(before=profile, target='ultralight')
            atomic(journal, json.dumps(saved) + '\n')
            settings = reconfigure(profile=saved['target'], sync_system=True, expected_profile=profile)
            return {'desktop_profile': settings['profile'], 'journal': saved}
        if saved is not None:
            if profile == saved['target']:
                profile = reconfigure(profile=saved['before'], sync_system=True, expected_profile=profile)['profile']
            elif profile != saved['before']:
                raise ValueError(_('Invalid arguments'))
            journal.unlink()
        return {'desktop_profile': profile, 'journal': None}


def register(parser):
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('audit').add_argument('--output', type=Path)
    actions.add_parser('plan')
    actions.add_parser('explain').add_argument('candidate', choices=REGISTRY)
    actions.add_parser('status')
    actions.add_parser('verify')
    actions.add_parser('apply').add_argument('candidate', choices=('desktop-profile',),
                                             nargs='?', default='desktop-profile')
    actions.add_parser('restore')
    for category in CATEGORIES:
        item = actions.add_parser(category)
        if category == 'codex':
            item.add_argument('--pid', action='append', type=int, default=[])
            item.add_argument('--config', type=Path)


def run(args):
    action = args.action
    if action == 'audit':
        memory = memory_audit()
        result = {category: inspect(category, memory=memory) for category in CATEGORIES}
        if args.output:
            with open(args.output, 'x', opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
                json.dump(result, stream, indent=2)
                stream.write('\n')
            print(args.output)
            return
    elif action in CATEGORIES:
        result = inspect(action, args)
    elif action == 'plan':
        result = REGISTRY
    elif action == 'explain':
        result = REGISTRY[args.candidate]
    elif action in ('apply', 'restore'):
        result = change(action)
    else:
        saved = status(state_root() / 'optimizer.json')
        profile = read_settings()['profile']
        system = system_profile()
        result = {'desktop_profile': profile, 'system_profile': system, 'journal': saved,
                  'verified': (saved is None or saved['target'] == profile)
                              and system == PROFILES[profile]}
        if action == 'verify' and not result['verified']:
            print(json.dumps(result, indent=2))
            return 1
    print(json.dumps(result, indent=2))
