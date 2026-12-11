"""Render Waybar for the current desktop size, locale and power policy."""

import json
import os
from pathlib import Path
import sys

from power import LOW_POWER, ROOT, read_settings, run
from hyprixe_i18n import _
from surfaces import stable_config, translate_waybar


def configuration(base, prefs, design):
    result = json.loads(base.read_text())
    geometry = design['geometry']
    eco = prefs['profile'] in LOW_POWER
    ultra = prefs['profile'] == 'ultralight'
    layout = prefs.get('layout', 'instrument')
    compact = eco or layout in ('compact', 'minimal')
    result.update(height=prefs.get('bar', geometry['compact_bar' if compact else 'bar']),
                  **{'margin-left': 0, 'margin-right': 0, 'margin-top': 0, 'fixed-center': True,
                     'name': layout})
    result['modules-center'] = ['clock#time']
    if prefs.get('date', True) and layout in ('instrument', 'technical'):
        result['modules-center'].append('clock#date')
    result['modules-left'] = ['custom/launcher', 'hyprland/workspaces', 'wlr/taskbar',
                              'group/traygroup', 'group/meters']
    result['modules-right'] = ['network', 'bluetooth', 'pulseaudio', 'backlight', 'battery',
                               'custom/discharge', 'custom/profile', 'custom/notifications',
                               'custom/quick', 'custom/power']
    result['group/meters'] = {
        'orientation': 'horizontal',
        'drawer': {'click-to-reveal': True, 'transition-duration': 0 if eco else design['motion']['transition']},
        'modules': ['custom/meters', 'idle_inhibitor'],
    }
    meters = ['cpu', 'memory', 'custom/temperature']
    target = result['modules-left'] if layout == 'technical' else result['group/meters']['modules']
    target.extend(meters)
    result['custom/meters'] = {'format': '≡', 'tooltip-format': _('System monitors')}
    executable = '"$HOME/.local/bin/hyprkill"'
    result['custom/launcher'] = {'format': 'HyprKILL', 'tooltip-format': _('Applications'),
                                 'on-click': '"${XDG_CONFIG_HOME:-$HOME/.config}/hypr/scripts/RofiLauncher.sh"'}
    result['custom/quick'] = {'format': '⊞', 'tooltip-format': _('Quick controls'),
                               'on-click': executable + ' control --quick'}
    result['hyprland/workspaces']['format'] = '{icon} {name}'
    result['hyprland/workspaces']['format-icons'] = {
        'active': '▰', 'empty': '·', 'urgent': '!', 'default': '▪',
    }
    result['custom/profile'] = {'exec': executable + ' power status --waybar',
                                'interval': 'once', 'return-type': 'json',
                                'on-click': executable + ' control'}
    result['custom/discharge'] = {'exec': executable + ' discharge', 'return-type': 'json',
                                  'interval': 90 if ultra else 45 if eco else 15, 'tooltip': False}
    result['custom/notifications'] = {'exec': 'swaync-client --subscribe-waybar', 'return-type': 'json',
                                       'format': '{icon}', 'format-icons': {
                                           'notification': '●', 'none': '○', 'dnd-notification': '⊘',
                                           'dnd-none': '⊘', 'inhibited-notification': '⊘', 'inhibited-none': '⊘'},
                                       'on-click': 'swaync-client --toggle-panel',
                                       'on-click-right': 'swaync-client --toggle-dnd'}
    result['network']['format-wifi'] += ' {signalStrength}%'
    result['pulseaudio']['format'] = ' {volume}% {format_source}'
    result['pulseaudio']['format-source'] = ''
    result['pulseaudio']['format-source-muted'] = ''
    result['wlr/taskbar'].update({'all-outputs': False, 'icon-size': 14})
    result['hyprland/workspaces'].pop('ignore-workspaces', None)
    if eco:
        result['group/traygroup']['drawer']['transition-duration'] = 0
        result['cpu']['interval'] = 30 if ultra else 15
        result['memory']['interval'] = 45 if ultra else 20
        result['custom/temperature']['interval'] = 60 if ultra else 30
        result['battery']['interval'] = 90 if ultra else 60
        result['network']['interval'] = 30 if ultra else 15
    hidden = set(design['hidden_modules'])
    for modules in ('modules-left', 'modules-right'):
        result[modules] = [item for item in result[modules] if item not in hidden]
    result['group/meters']['modules'] = [item for item in result['group/meters']['modules'] if item not in hidden]
    if 'custom/traylauncher' in hidden:
        result['modules-left'].remove('group/traygroup')
    return result


def output_layout(config, name=None, width=None):
    result = json.loads(json.dumps(config))
    if name:
        result['output'] = name
    small = width is not None and width < 1050
    if small or result['name'] in ('compact', 'minimal'):
        if 'clock#date' in result['modules-center']:
            result['modules-center'].remove('clock#date')
        drawer = result['group/meters']['modules']
        for modules, items in (
            (result['modules-right'], ('bluetooth', 'backlight', 'custom/discharge')),
            (result['modules-left'], ('cpu', 'memory', 'temperature', 'custom/temperature')),
        ):
            for item in items:
                if item in modules:
                    modules.remove(item)
                    drawer.append(item)
        result['custom/launcher']['format'] = 'HK'
        result['hyprland/workspaces']['format'] = '{name}'
        result['network']['format-wifi'] = ''
        result['pulseaudio']['format'] = ' {volume}%'
    if result['name'] == 'minimal' and 'wlr/taskbar' in result['modules-left']:
        result['modules-left'].remove('wlr/taskbar')
        result['group/traygroup']['modules'].append('wlr/taskbar')
    return result


def native_eco_sensors(config, sysfs=Path('/sys/class')):
    """Use native readers when the machine exposes unambiguous sensors."""
    sensors = next((modules for modules in (config['modules-left'], config['group/meters']['modules'])
                    if 'custom/temperature' in modules), [])
    chips = sorted((sysfs / 'hwmon').glob('hwmon*')) if sensors else []
    for chip in chips:
        try:
            if (chip / 'name').read_text().strip() != 'coretemp':
                continue
            for label in sorted(chip.glob('temp*_label')):
                sensor = label.with_name(label.name.replace('_label', '_input'))
                if label.read_text().startswith('Package id ') and sensor.is_file():
                    config['temperature'] = {
                        'hwmon-path': str(sensor), 'interval': config['custom/temperature']['interval'],
                        'format': ' {temperatureC}°C', 'warning-threshold': 80,
                        'critical-threshold': 90, 'format-warning': ' {temperatureC}°C',
                        'format-critical': ' {temperatureC}°C',
                    }
                    sensors[sensors.index('custom/temperature')] = 'temperature'
                    break
            if 'temperature' in sensors:
                break
        except OSError:
            continue
    batteries = []
    for supply in sorted((sysfs / 'power_supply').glob('*')):
        try:
            if (supply / 'type').read_text().strip() == 'Battery':
                batteries.append(supply)
        except OSError:
            continue
    if len(batteries) == 1 and (batteries[0] / 'power_now').is_file():
        battery = config['battery']
        battery['format-discharging'] = battery['format'] + ' {power:.1f} W'
        if 'custom/discharge' in config['modules-right']:
            config['modules-right'].remove('custom/discharge')


def launch(binary, base, style):
    from design import Design
    prefs = read_settings()
    config = configuration(Path(base), prefs, Design().system)
    if prefs['profile'] in LOW_POWER:
        native_eco_sensors(config)
    try:
        monitors = json.loads(run('hyprctl', '-j', 'monitors'))
    except (ValueError, OSError):
        monitors = []
    # Narrow or highly scaled displays keep primary controls visible and put
    # secondary controls in the existing click-to-reveal meter drawer.
    configs = [output_layout(config, monitor['name'], monitor['width'] / monitor['scale'])
               for monitor in monitors if not monitor.get('disabled')]
    data = [translate_waybar(item) for item in configs] if configs else translate_waybar(output_layout(config))
    path = stable_config(json.dumps(data, ensure_ascii=False))
    os.execv(binary, [binary, '-c', path, '-s', style])
