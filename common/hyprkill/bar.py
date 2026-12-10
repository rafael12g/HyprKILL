"""Render Waybar for the current desktop size, locale and power policy."""

import json
import os
from pathlib import Path
import sys

from power import ROOT, read_settings, run
from hyprixe_i18n import _
from surfaces import stable_config, translate_waybar


def configuration(base, prefs, design):
    result = json.loads(base.read_text())
    geometry = design['geometry']
    eco = prefs['profile'] == 'eco'
    result.update(height=prefs.get('bar', geometry['compact_bar' if eco else 'bar']),
                  **{'margin-left': 0, 'margin-right': 0, 'margin-top': 0, 'fixed-center': True})
    result['modules-center'] = ['clock#time', 'clock#date']
    # Preserve the taskbar, the original tray drawer and every system control.
    result['modules-left'] = ['hyprland/workspaces', 'cpu', 'memory', 'custom/temperature', 'wlr/taskbar', 'group/traygroup']
    result['modules-right'] = ['group/meters', 'custom/profile', 'network', 'bluetooth', 'pulseaudio', 'backlight',
                               'battery', 'custom/discharge', 'custom/notifications', 'custom/power']
    result['group/meters'] = {
        'orientation': 'horizontal', 'drawer': {'click-to-reveal': True, 'transition-duration': 0 if eco else 80},
        'modules': ['custom/meters', 'idle_inhibitor'],
    }
    result['custom/meters'] = {'format': '≡', 'tooltip-format': _('System monitors')}
    executable = '"$HOME/.local/bin/hyprkill"'
    result['custom/profile'] = {'exec': executable + ' power status --waybar',
                                'interval': 'once', 'return-type': 'json',
                                'on-click': executable + ' control'}
    result['custom/discharge'] = {'exec': executable + ' discharge', 'return-type': 'json',
                                  'interval': 45 if eco else 15, 'tooltip': False}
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
        result['cpu']['interval'] = 15
        result['memory']['interval'] = 20
        result['custom/temperature']['interval'] = 30
        result['battery']['interval'] = 60
        result['network']['interval'] = 15
    return result


def launch(binary, base, style):
    from design import Design
    config = configuration(Path(base), read_settings(), Design().system)
    try:
        monitors = json.loads(run('hyprctl', '-j', 'monitors'))
    except (ValueError, OSError):
        monitors = []
    # Narrow or highly scaled displays keep primary controls visible and put
    # secondary controls in the existing click-to-reveal meter drawer.
    configs = []
    for monitor in monitors:
        if monitor.get('disabled'):
            continue
        per_output = json.loads(json.dumps(config))
        per_output['output'] = monitor['name']
        if monitor['width'] / monitor['scale'] < 1050:
            secondary = ['bluetooth', 'backlight', 'custom/discharge']
            per_output['modules-right'] = [item for item in config['modules-right'] if item not in secondary]
            per_output['group/meters']['modules'].extend(secondary)
            per_output['modules-center'].remove('clock#date')
            per_output['modules-left'].remove('custom/temperature')
            per_output['group/meters']['modules'].append('custom/temperature')
        configs.append(per_output)
    path = stable_config(json.dumps([translate_waybar(item) for item in configs] if configs
                                    else translate_waybar(config), ensure_ascii=False))
    os.execv(binary, [binary, '-c', path, '-s', style])
