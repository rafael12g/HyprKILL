"""Manage the HyprKILL desktop."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

if __name__ == '__main__' and sys.argv[1:] == ['discharge']:
    from telemetry import main as discharge
    discharge()
    sys.exit()

sys.dont_write_bytecode = True
from theme import ROOT, Theme, legacy
import power
from hyprixe_i18n import _


VERSION = '0.2.0'


def main(argv=None):
    cli = argparse.ArgumentParser(prog='hyprkill', description=_('Manage the HyprKILL desktop.'))
    commands = cli.add_subparsers(dest='command', required=True)
    for name in ('help', 'version', 'status', 'discharge'):
        commands.add_parser(name)
    commands.add_parser('control').add_argument('--quick', action='store_true')
    commands.add_parser('autostart')
    commands.add_parser('notifications')
    bar = commands.add_parser('bar')
    bar.add_argument('binary')
    bar.add_argument('config')
    bar.add_argument('style')
    doctor = commands.add_parser('doctor')
    doctor.add_argument('--json', action='store_true')
    for name in ('backup', 'restore', 'install', 'update', 'reinstall', 'uninstall'):
        item = commands.add_parser(name)
        item.add_argument('options', nargs=argparse.REMAINDER)
    theme = commands.add_parser('theme')
    themes = theme.add_subparsers(dest='action', required=True)
    for action in ('status', 'list', 'default', 'wallpaper-default', 'verify'):
        themes.add_parser(action)
    from design import Design
    selection = themes.add_parser('apply')
    selection.add_argument('variant', choices=Design().themes)
    selection.add_argument('--wallpaper', type=Path)
    themes.add_parser('accent').add_argument('colour')
    themes.add_parser('wallpaper').add_argument('image', type=Path)
    energy = commands.add_parser('power')
    energy_actions = energy.add_subparsers(dest='action', required=True)
    energy_actions.add_parser('status').add_argument('--waybar', action='store_true')
    energy_actions.add_parser('set').add_argument('profile', choices=power.PROFILES)
    energy_actions.add_parser('auto').add_argument('state', choices=('on', 'off', 'tick'))
    supplied = sys.argv[1:] if argv is None else argv
    if supplied and supplied[0] in ('benchmark', 'browser', 'cleanup', 'gpu', 'optimize'):
        from importlib import import_module

        name = supplied[0]
        module = import_module('optimizer' if name == 'optimize' else name)
        parser = argparse.ArgumentParser(prog=f'hyprkill {name}')
        module.register(parser)
        module_args = parser.parse_args(supplied[1:])
        if name == 'benchmark' and module_args.action is None:
            parser.print_help()
            return
        return module.run(module_args)
    for name in ('benchmark', 'browser', 'cleanup', 'gpu', 'optimize'):
        commands.add_parser(name)
    maintenance = ('backup', 'restore', 'install', 'update', 'reinstall', 'uninstall')
    if supplied and supplied[0] in maintenance:
        install = Path(json.loads((ROOT / 'install.json').read_text())['installer'])
        if not install.is_file():
            raise ValueError(str(install))
        os.execv(sys.executable, [sys.executable, str(install), *supplied])
    args = cli.parse_args(supplied)
    if args.command == 'help':
        cli.print_help()
    elif args.command == 'version':
        print(VERSION)
    elif args.command == 'theme':
        manager = Theme()
        if args.action == 'list':
            print('\n'.join(manager.design.themes))
        elif args.action in ('status', 'verify'):
            from engine import sha, validate_outputs
            with manager.locked():
                saved = manager.load_state()
                cache = manager.cache_status(saved)
                if args.action == 'verify':
                    for variant in manager.design.themes:
                        manager.validate_generation_palette(manager.design.palette(variant))
                    if cache != 'valid':
                        raise ValueError(cache)
                    current = manager.read()
                    wallpaper = Path(current['wallpaper'])
                    if (not manager.current_wallpaper.is_symlink() or
                            manager.current_wallpaper.resolve(strict=True) != wallpaper or
                            sha(wallpaper) != current['wallpaper_hash']):
                        raise ValueError(_('Invalid wallpaper link'))
                    validate_outputs(manager.current)
            print(json.dumps({'theme': (saved or {}).get('variant', 'inferno'), 'cache': cache,
                              'wallpaper': (saved or {}).get('wallpaper')}, indent=2))
        elif args.action == 'apply':
            manager.select(variant=args.variant, wallpaper=args.wallpaper)
        elif args.action == 'accent':
            from design import valid_accent
            colour = None if args.colour == 'default' else valid_accent(args.colour)
            if colour is None and args.colour != 'default':
                raise ValueError(_('Invalid arguments'))
            manager.select(accent=colour)
        elif args.action == 'wallpaper':
            manager.select(wallpaper=args.image)
        elif args.action == 'default':
            manager.select(variant='inferno', accent=None)
        elif args.action == 'wallpaper-default':
            manager.select(default=True)
    elif args.command == 'power':
        if args.action == 'status':
            prefs = power.read_settings()
            if args.waybar:
                print(json.dumps({'text': prefs['profile'].upper(), 'class': prefs['profile']}))
            else:
                print(json.dumps(dict(prefs, system=power.system_profile()), indent=2))
        elif args.action == 'set':
            power.reconfigure(profile=args.profile, sync_system=True)
        elif args.state == 'tick':
            current = power.read_settings()
            ac = power.connected_to_ac()
            target = 'balanced' if ac else 'eco'
            if current.get('auto') and current['profile'] != 'ultralight' and ac is not None and current['profile'] != target:
                power.reconfigure(profile=target, sync_system=True, require_auto=True)
        else:
            active = args.state == 'on'
            if active and (not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE') or power.system_profile() is None or power.connected_to_ac() is None):
                raise ValueError(_('Power automation unavailable'))
            power.reconfigure(settings={'auto': active})
            try:
                power.run('systemctl', '--user', 'start' if active else 'stop', 'hyprkill-power.timer')
                if active:
                    main(['power', 'auto', 'tick'])
            except (OSError, ValueError, subprocess.SubprocessError):
                power.reconfigure(settings={'auto': not active})
                if active:
                    power.run('systemctl', '--user', 'stop', 'hyprkill-power.timer', check=False)
                raise
    elif args.command == 'autostart':
        import re
        config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
        apps = config / 'hypr/UserConfigs/hyprkill-autostart.list'
        if apps.is_file():
            for line in apps.read_text().splitlines():
                app = line.strip()
                if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*[.]desktop', app):
                    subprocess.Popen(['uwsm', 'app', '--', 'gtk-launch', app], start_new_session=True)
        if power.read_settings().get('auto'):
            power.run('systemctl', '--user', 'start', 'hyprkill-power.timer')
    elif args.command == 'notifications':
        from surfaces import stable_config
        config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'swaync/config.json'
        data = json.loads(config.read_text())
        widgets = data['widget-config']
        for name, keys in {'title': ('text', 'button-text'), 'dnd': ('text',)}.items():
            for key in keys:
                if key in widgets.get(name, {}):
                    widgets[name][key] = _(widgets[name][key])
        os.execvp('swaync', ['swaync', '-c', stable_config(json.dumps(data, ensure_ascii=False))])
    elif args.command == 'bar':
        from bar import launch
        launch(args.binary, args.config, args.style)
    elif args.command == 'discharge':
        from telemetry import main as discharge
        discharge()
    elif args.command == 'control':
        from control import main as control
        return control(quick=args.quick)
    else:
        saved = Theme().load_state() or {}
        diagnostics = {'version': VERSION, 'theme': saved.get('variant', 'inferno'),
                       'desktop': power.read_settings(),
                       'programs': {name: shutil.which(name) for name in
                                    ('Hyprland', 'uwsm', 'waybar', 'rofi', 'hyprlock', 'hypridle',
                                     'kitty', 'dolphin', 'awww', 'wallust', 'swaync', 'gdbus')}}
        if args.command == 'doctor':
            diagnostics['configerrors'] = power.run('hyprctl', 'configerrors', '-j', check=False)
            diagnostics['renderer'] = power.run('hyprctl', 'systeminfo', check=False).splitlines()[:12]
        print(json.dumps(diagnostics, indent=2))


if __name__ == '__main__':
    try:
        if len(sys.argv) > 1 and sys.argv[1] == '_legacy-theme':
            legacy(sys.argv[2:])
        else:
            sys.exit(main())
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
