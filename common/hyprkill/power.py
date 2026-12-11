"""Apply independent desktop and system power profiles."""

from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess

from theme import Theme, ROOT
from engine import atomic, parse_config_errors
from hyprixe_i18n import _


PROFILES = {'ultralight': 'power-saver', 'eco': 'power-saver', 'balanced': 'balanced', 'performance': 'performance'}
LOW_POWER = ('eco', 'ultralight')
BAR_LAYOUTS = ('instrument', 'minimal', 'compact', 'technical')
EFFECTS = ('off', 'precise', 'cinematic')
SERVICE = 'org.freedesktop.UPower.PowerProfiles'
OBJECT = '/org/freedesktop/UPower/PowerProfiles'
MODE = re.compile(r'(\d+x\d+)@(\d+(?:\.\d+)?)Hz')
OUTPUT = re.compile(r'(eDP|LVDS)-[A-Za-z0-9-]+')
SETTINGS = {'border': (0, 6), 'inner': (0, 20), 'outer': (0, 40),
            'opacity': (.85, 1), 'bar': (22, 38), 'refresh': (48, 480)}


def run(*argv, check=True):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=15)
    if check and (result.returncode or (argv[0] == 'hyprctl' and result.stdout.lstrip().startswith('error'))):
        message = result.stderr.strip() or result.stdout.strip()
        raise ValueError(f'{argv[0]}: {message}')
    return result.stdout.strip() if result.returncode == 0 else ''


def system_profile(value=None):
    if value is not None and value not in PROFILES.values():
        raise ValueError(value)
    for service, path in ((SERVICE, OBJECT), ('net.hadess.PowerProfiles', '/net/hadess/PowerProfiles')):
        address = ['gdbus', 'call', '--system', '--dest', service, '--object-path', path]
        property_args = [service, 'ActiveProfile']
        get = [*address, '--method', 'org.freedesktop.DBus.Properties.Get', *property_args]
        match = re.fullmatch(r"\(<'([a-z-]+)'>,\)", run(*get, check=False))
        if not match or match[1] not in PROFILES.values():
            continue
        if value is None or value == match[1]:
            return match[1]
        set_profile = [*address, '--method', 'org.freedesktop.DBus.Properties.Set', *property_args,
                       f"<'{value}'>"]
        if run(*set_profile, check=False) == '()':
            if run(*get, check=False) == f"(<'{value}'>,)":
                return value
            run(*set_profile[:-1], f"<'{match[1]}'>", check=False)
        return None
    return None


def state_root():
    return Path(os.environ.get('XDG_STATE_HOME', Path.home() / '.local/state')) / 'hyprkill'


def read_settings():
    root = state_root()
    path = root / 'desktop.lua'
    if not path.exists():
        return {'profile': 'balanced'}
    # The first line is a machine-readable Lua comment, serving as the state.
    with path.open() as stream:
        marker = stream.readline()
    if not marker.startswith('-- '):
        raise ValueError(_('Invalid arguments'))
    return validate_settings(json.loads(marker[3:]))


def validate_settings(prefs):
    if prefs.get('profile') not in PROFILES:
        raise ValueError(_('Invalid arguments'))
    for key, value in prefs.items():
        if key == 'profile':
            continue
        if key == 'mode':
            if not isinstance(value, dict) or set(value) != {'output', 'mode'} or not OUTPUT.fullmatch(value['output']) or not MODE.fullmatch(value['mode'] + 'Hz'):
                raise ValueError(_('Invalid arguments'))
        elif key == 'layout' and value in BAR_LAYOUTS:
            continue
        elif key == 'effects' and value in EFFECTS:
            continue
        elif key in ('animations', 'auto', 'date'):
            if type(value) is not bool:
                raise ValueError(_('Invalid arguments'))
        elif key not in SETTINGS or type(value) not in ((int, float) if key in ('opacity', 'refresh') else (int,)) or not SETTINGS[key][0] <= value <= SETTINGS[key][1]:
            raise ValueError(_('Invalid arguments'))
    return prefs


def write_settings(prefs):
    validate_settings(prefs)
    root = state_root()
    values = []
    for key, value in prefs.items():
        if key == 'mode':
            fields = ', '.join(f'{name} = {json.dumps(item)}' for name, item in value.items())
            values.append('mode = { ' + fields + ' }')
        else:
            values.append(f'{key} = {json.dumps(value)}')
    text = '-- ' + json.dumps(prefs, sort_keys=True) + '\nreturn { ' + ', '.join(values) + ' }\n'
    atomic(root / 'desktop.lua', text)


@contextmanager
def locked():
    root = state_root()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(root / 'power.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def panel_mode(monitors, profile, requested=None):
    for monitor in monitors:
        output = monitor['name']
        if not OUTPUT.fullmatch(output) or monitor.get('mirrorOf') not in (None, '', 'none') or monitor.get('disabled'):
            continue
        dimensions = f"{monitor['width']}x{monitor['height']}"
        modes = [match for item in monitor.get('availableModes', [])
                 if (match := MODE.fullmatch(item)) and match[1] == dimensions]
        if not modes:
            continue
        if requested is not None:
            target = requested
        elif profile in LOW_POWER:
            target = 60
        else:
            target = max(float(mode[2]) for mode in modes)
        match = min(modes, key=lambda mode: abs(float(mode[2]) - target))
        if abs(float(match[2]) - target) <= 0.6:
            return {'output': output, 'mode': match[0][:-2]}
    return None


def reconfigure(*, profile=None, settings=None, sync_system=False, offline=False, require_auto=False,
                expected_profile=None):
    if not (ROOT / 'install.json').is_file() and not offline:
        raise ValueError(_('Invalid arguments'))
    with locked():
        previous = read_settings()
        if expected_profile is not None and previous['profile'] != expected_profile:
            raise ValueError(_('Invalid arguments'))
        if require_auto and not previous.get('auto'):
            return previous
        path = state_root() / 'desktop.lua'
        before = path.read_text() if path.is_file() else None
        new = dict(previous, **(settings or {}))
        if profile:
            new['profile'] = profile
        active = bool(os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')) and not offline
        if active and (profile or new['profile'] == 'balanced' and settings and 'refresh' in settings):
            monitors = json.loads(run('hyprctl', '-j', 'monitors'))
            new.pop('mode', None)
            mode = panel_mode(monitors, new['profile'], None if (new['profile'] in LOW_POWER or new['profile'] == 'performance') else new.get('refresh'))
            if mode:
                new['mode'] = mode
            elif settings and 'refresh' in settings:
                raise ValueError(_('Invalid arguments'))
        current_system = system_profile() if sync_system and not offline else None
        desired = PROFILES[new['profile']]
        if sync_system and not offline and current_system is None:
            raise ValueError(SERVICE)
        if current_system is not None and current_system != desired and system_profile(desired) is None:
            raise ValueError(f'{SERVICE}: {desired}')
        try:
            write_settings(new)
            if active:
                run('hyprctl', 'reload')
                errors = parse_config_errors(run('hyprctl', 'configerrors', '-j'))
                if errors:
                    raise ValueError('\n'.join(errors))
                if profile or settings and {'bar', 'layout', 'date'}.intersection(settings):
                    run('systemctl', '--user', 'try-restart', 'waybar.service')
        except BaseException:
            if before is None:
                path.unlink(missing_ok=True)
            else:
                atomic(path, before)
            if current_system is not None and current_system != desired:
                system_profile(current_system)
            if active:
                run('hyprctl', 'reload', check=False)
                run('systemctl', '--user', 'try-restart', 'waybar.service', check=False)
            raise
        return new


def connected_to_ac(root=Path('/sys/class/power_supply')):
    statuses = []
    for node in root.glob('*'):
        try:
            if (node / 'type').read_text().strip() == 'Mains':
                statuses.append((node / 'online').read_text().strip() == '1')
        except OSError:
            continue
    return any(statuses) if statuses else None
