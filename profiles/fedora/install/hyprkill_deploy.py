"""Install the HyprKILL Fedora overlay on a working Hyprixe session."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

sys.dont_write_bytecode = True
from fedora_deploy import ROOT, deployment, locked, platform_payload, require_fedora, transactions
from hyprixe_i18n import _

APP = ROOT / 'common/hyprkill'
sys.path.insert(0, str(APP))
from theme import RESOURCES
from design import Design
from qt_theme import kde_scheme, kvantum


SCOPE = 'hyprkill'
REQUIRED = ('Hyprland', 'hyprctl', 'uwsm', 'waybar', 'rofi', 'kitty', 'zsh',
            'hyprlock', 'hypridle', 'wlogout', 'swaync', 'swaync-client', 'awww',
            'dolphin', 'gdbus', 'hyprixe-i18n', 'hyprixe-display', 'hyprixe-session')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def content(home, roots):
    config, data = roots['config'], roots['data']
    design = Design(config=config)
    app = data / 'hyprkill'
    hypr = config / 'hypr'
    cache = roots['cache'] / 'hyprkill/theme/current'
    old_cache = roots['cache'] / 'hyprixe/theme/current'
    old_wallpaper = data / 'hyprixe/current-wallpaper'
    normal = platform_payload(home, roots, 'native')
    result = {}

    def put(path, text, mode=0o644):
        result[path] = (text.encode() if isinstance(text, str) else text, mode)

    def upstream(path):
        return normal[path][0].decode()

    def visual(name):
        return (design.render(APP / 'design' / name)
                .replace('@THEME_PATH@', str(cache))
                .replace('@WALLPAPER_PATH@', str(app / 'current-wallpaper')))

    for path in sorted(APP.rglob('*')):
        if path.is_file() and (path.suffix in ('.py', '.json', '.jpg', '.css', '.conf', '.lua', '.rasi', '.svg') and not path.name.endswith('.pyc')):
            put(app / path.relative_to(APP), path.read_bytes())
    for name in ('engine.py', 'hyprland_errors.py', 'wallust.toml', 'raw.json', 'defaults/frosted-glass.json'):
        put(app / 'theme-engine' / name, (RESOURCES / name).read_bytes())
    for path in (RESOURCES / 'templates').glob('*'):
        put(app / 'theme-engine/templates' / path.name, path.read_bytes())
    put(data / 'applications/org.hyprkill.Control.desktop', """[Desktop Entry]
Type=Application
Name=HyprKILL
Icon=org.hyprkill.Control
Exec=hyprkill control
Terminal=false
Categories=Settings;DesktopSettings;
""")
    icon = 'org.hyprkill.Control.svg'
    put(data / 'icons/hicolor/scalable/apps' / icon, (APP / 'design/icons' / icon).read_bytes())
    put(app / 'install.json', json.dumps({'installer': str(Path(__file__).resolve())}) + '\n')
    put(app / 'design/fallback.lua', visual('hyprland.lua'))
    put(app / 'design/desktop.lua', visual('desktop.lua'))
    for binary in ('hyprkill', 'hyprkill-theme', 'hyprkill-power', 'hyprixe-theme'):
        put(home / '.local/bin' / binary, (APP / 'launcher.sh').read_bytes(), 0o755)
    entry = hypr / 'hyprland.lua'
    load = '''
-- Load the HyprKILL desktop before personal appearance and monitor overrides.
local data = os.getenv("XDG_DATA_HOME") or os.getenv("HOME") .. "/.local/share"
dofile(data .. "/hyprkill/design/desktop.lua")
'''
    text = upstream(entry).replace('"UserConfigs/user_decorations.lua", ', '')
    text = text.replace('"UserConfigs/user_animations.lua", ', '').replace('"UserConfigs/monitors.lua", ', '')
    # Load personal animation and monitor files after HyprKILL and keep
    # their existing paths. The original Frosted decorations are replaced
    # by the overlay; an edited original is detected during preflight.
    put(entry, text + load + '''dofile(base .. "UserConfigs/user_animations.lua")
dofile(base .. "UserConfigs/monitors.lua")
local personal = io.open(base .. "UserConfigs/hyprkill.lua", "r")
if personal then
  personal:close()
  dofile(base .. "UserConfigs/hyprkill.lua")
end
HYPRKILL_ENFORCE_ECO()
''')
    keybinds = hypr / 'lua/keybinds.lua'
    put(keybinds, upstream(keybinds))
    startup = hypr / 'lua/startup.lua'
    put(startup, upstream(startup))
    put(hypr / 'hyprlock.conf', visual('hyprlock-shell.conf'))
    idle = hypr / 'hypridle.conf'
    put(idle, upstream(idle).replace('timeout = 600', 'timeout = 240')
                            .replace('timeout = 720', 'timeout = 300'))
    for path in sorted(hypr_path for hypr_path in normal if hypr_path.is_relative_to(hypr / 'rofi') and hypr_path.suffix == '.rasi'):
        text = upstream(path).replace(str(old_cache), str(cache)).replace(str(old_wallpaper), str(app / 'current-wallpaper'))
        text = re.sub(r'(border-radius:\s*)[^;]+;', r'\g<1>0px;', text)
        if path.name == 'Frosted-Glass-Common.rasi':
            text += '\n' + visual('rofi-shell.rasi')
        if path.name == 'Frosted-Glass-Launcher.rasi':
            text += '\n' + visual('rofi-launcher.rasi')
        put(path, text)
    kitty = config / 'kitty/kitty.conf'
    kitty_text = upstream(kitty).replace(str(old_cache), str(cache)).replace('background_opacity 0.92', 'background_opacity 1.0')
    kitty_text = re.sub(r'^font_family .*$', 'font_family ' + design.system['type']['mono'],
                        kitty_text, flags=re.MULTILINE)
    kitty_text = re.sub(r'^window_padding_width .*$', f"window_padding_width {design.system['geometry']['terminal_padding']}",
                        kitty_text, flags=re.MULTILINE)
    put(kitty, kitty_text + '\nglobinclude conf.d/*.conf\n')
    put(config / 'wlogout/style.css', visual('session.css'))
    layout = config / 'wlogout/layout'
    first, rest = upstream(layout).split('}\n', 1)
    suspend = (APP / 'design/session-layout.json').read_text().strip()
    put(layout, first + '}\n' + suspend + '\n' + rest)
    for action in ('lock', 'suspend', 'logout', 'shutdown', 'reboot'):
        icon = (APP / 'design/icons' / f'{action}.svg').read_text()
        put(config / 'wlogout/icons' / f'{action}.svg',
            icon.replace('currentColor', design.palette('inferno')['foreground']))
    session = home / '.local/bin/hyprixe-session'
    text = upstream(session).replace("'reboot': _('Restart')", "'reboot': _('Restart'), 'suspend': _('Suspend')")
    text = text.replace("'reboot': ['systemctl', 'reboot']", "'reboot': ['systemctl', 'reboot'], 'suspend': ['systemctl', 'suspend']")
    text = text.replace("'--buttons-per-row', '4'", "'--buttons-per-row', '5'").replace("'shutdown', 'reboot'))", "'shutdown', 'reboot', 'suspend'))")
    put(session, text, 0o755)
    put(config / 'swaync/style.css', visual('swaync-style.css'))
    put(config / 'swaync/config.json', (APP / 'design/notify.json').read_bytes())
    # Keep localization at runtime, using the locale inherited from UWSM.
    swaync = config / 'systemd/user/swaync.service.d/hyprixe.conf'
    put(swaync, upstream(swaync) + 'ExecStart=\nExecStart="%h/.local/bin/hyprkill" notifications\n')
    bar = hypr / 'waybar/style/Frosted-Glass.css'
    put(bar, visual('bar.css'))
    service = config / 'systemd/user/waybar.service.d/hyprixe.conf'
    put(service, re.sub(r'ExecStart="[^\n]*?" waybar ', 'ExecStart="%h/.local/bin/hyprkill" bar ', upstream(service)))
    for name in ('hyprkill-power.service', 'hyprkill-power.timer', 'hyprkill-startup.service'):
        put(config / 'systemd/user' / name, (APP / 'design' / name).read_bytes())
    put(config / 'systemd/user/hyprixe-session.target.d/hyprkill.conf', '[Unit]\nWants=hyprkill-startup.service\n')
    panel = data / 'hyprixe/panels/hyprixe_panel.py'
    panel_css = re.sub(r'(border-radius: )\d+px', r'\g<1>0px', upstream(panel))
    put(panel, panel_css.replace('hyprixe/theme/current', 'hyprkill/theme/current'))
    temp = hypr / 'waybar/scripts/temperature.py'
    put(temp, upstream(temp).replace("'class': 'temperature'", "'class': 'critical' if value >= 90 else 'warning' if value >= 80 else 'temperature'"))
    for path in (APP / 'ui').rglob('*.in'):
        put(app / path.relative_to(APP).with_suffix(''), design.render(path))
    gtk = visual('gtk.css').replace('.hyprkill {', 'window {').replace('.hyprkill ', '')
    for api in ('gtk-3.0', 'gtk-4.0'):
        for name in ('gtk.css', 'gtk-dark.css'):
            put(data / 'themes/HyprKILL' / api / name, gtk)
    palette = design.palette('inferno')
    for path in normal:
        if path.name == 'HyprixeFrostedDolphin.colors':
            put(path, kde_scheme(upstream(path), palette))
        if path.is_relative_to(config / 'Kvantum') and path.suffix in ('.kvconfig', '.svg') and path.parent != config / 'Kvantum':
            put(path, kvantum(upstream(path), palette, path.suffix))
    for path, pair in deployment.locale_payload(data).items():
        result[path] = pair
    p10k = home / '.p10k.zsh'
    text = upstream(p10k)
    for old, role in {'#4d7a8a':'border', '#7ed6ff':'accent', '#b4f9f8':'accent_alt',
                      '#cbe2e8':'foreground_muted', '#f7768e':'error'}.items():
        text = text.replace(old, palette[role])
    text = text.replace("'%n'", "'%n@%m'")
    text = text.replace('  typeset -g POWERLEVEL9K_CONTEXT_TEMPLATE', '  typeset -g POWERLEVEL9K_ALWAYS_SHOW_CONTEXT=true\n  typeset -g POWERLEVEL9K_CONTEXT_TEMPLATE')
    text = text.replace('╭─', '┌─').replace('╰─', '└─').replace("=''", "=''")
    put(p10k, text)
    zsh = home / '.zshrc'
    put(zsh, upstream(zsh) + '''
# Optional greeting, printed once after Instant Prompt has initialized.
if [[ ${HYPRKILL_GREETING:-0} == 1 && -t 1 ]]; then
  autoload -Uz add-zsh-hook
  function _hyprkill_greeting() {
    add-zsh-hook -d precmd _hyprkill_greeting
    print -P '%F{red}╷%f  %BHyprKILL%b'
  print -P '%F{red}╵%f  Inferno Premium'
  }
  add-zsh-hook precmd _hyprkill_greeting
fi
''')
    return result, normal


def manifests(home, roots):
    base = roots['state'] / 'hyprixe/backups'
    deployment.guard(base / '.check', home)
    output = []
    for path in sorted(base.glob('*'), reverse=True):
        if path.is_symlink() or not (path / 'complete').is_file():
            continue
        document = deployment.read_manifest(path)
        if document.get('scope') == SCOPE and document.get('home') == str(home) and not document.get('restored'):
            output.append((path, document))
    return output


def planned(home, roots, reinstall=False):
    desired, upstream = content(home, roots)
    overlay = manifests(home, roots)
    trusted = {}
    for backup_path, manifest in [*overlay, *transactions(home, roots)]:
        if manifest.get('restored'):
            continue
        for item in manifest['files']:
            trusted.setdefault(Path(item['target']), item['after'])
    user_decor = roots['config'] / 'hypr/UserConfigs/user_decorations.lua'
    if deployment.digest(user_decor) != digest(upstream[user_decor][0]):
        raise ValueError(f'{user_decor}: ' + _('Save personal decorations in UserConfigs/hyprkill.lua'))
    conflicts = []
    for target, (data, mode) in list(desired.items()):
        deployment.guard(target, home)
        current = deployment.digest(target)
        if current == digest(data):
            continue
        previous = upstream.get(target)
        if current is None and (target not in trusted or reinstall):
            continue
        if current is not None and (current == trusted.get(target) or previous and current == digest(previous[0])):
            continue
        conflicts.append(str(target))
    if conflicts:
        raise ValueError(_('Files changed since installation; save your edits first. Nothing restored:\n') + '\n'.join(conflicts))
    return desired


def native_check(config):
    command = ['Hyprland', '--verify-config', '-c', str(config)]
    environment = dict(os.environ)
    for var in ('HYPRLAND_INSTANCE_SIGNATURE', 'DISPLAY', 'WAYLAND_DISPLAY', 'DBUS_SESSION_BUS_ADDRESS'):
        environment.pop(var, None)
    with tempfile.TemporaryDirectory(prefix='hyprkill-verify-') as runtime:
        environment['XDG_RUNTIME_DIR'] = runtime
        result = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError(result.stderr + result.stdout)


def refresh_live(home):
    if not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
        return
    subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True, timeout=15)
    executable = home / '.local/bin/hyprixe-theme'
    subprocess.run([str(executable), 'restore'], check=True, timeout=55)
    subprocess.run(['systemctl', '--user', 'try-restart', 'waybar.service', 'swaync.service', 'hypridle.service'], check=True, timeout=20)


def check_dependencies(home, roots):
    require_fedora()
    missing = [name for name in REQUIRED if shutil.which(name) is None]
    for path in (roots['config'] / 'hypr/hyprland.lua',
                 roots['data'] / 'hyprixe/powerlevel10k/powerlevel10k.zsh-theme'):
        if not path.is_file():
            missing.append(str(path))
    if missing:
        raise ValueError('\n'.join(missing))


def create_snapshot(home, roots, files):
    state = roots['state'] / 'hyprkill'
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, filename = tempfile.mkstemp(prefix='backup-', suffix='.tar.gz', dir=state)
    with os.fdopen(fd, 'wb') as stream, tarfile.open(fileobj=stream, mode='w:gz') as archive:
        for path in [*files, state / 'theme.json', state / 'desktop.lua']:
            deployment.guard(path, home)
            if path.exists() or path.is_symlink():
                archive.add(path, arcname=path.relative_to(home), recursive=False)
    print(filename)


def restore_snapshot(home, roots, filename, dry):
    state = roots['state'] / 'hyprkill'
    if Path(filename).name != filename or not re.fullmatch(r'backup-[A-Za-z0-9_]+[.]tar[.]gz', filename):
        raise ValueError(_('Invalid arguments'))
    source = state / filename
    deployment.guard(source, home)
    if source.is_symlink() or source.stat().st_uid != os.getuid():
        raise ValueError(str(source))
    known, original = content(home, roots)
    allowed = {*known, state / 'theme.json', state / 'desktop.lua'}
    desired = {}
    with tarfile.open(source, 'r:gz') as archive:
        for member in archive:
            path = home / member.name
            if (path not in allowed or path in desired or not member.isfile() or
                    member.size > 5_000_000 or member.mode & ~0o777):
                raise ValueError(member.name)
            deployment.guard(path, home)
            with archive.extractfile(member) as stream:
                desired[path] = (stream.read(), member.mode & 0o777)
    if not desired:
        raise ValueError(str(source))
    return deployment.install(home, roots, 'native', dry=dry, custom_files=desired, scope=SCOPE)


def main():
    parser = argparse.ArgumentParser(description=_('Install or restore HyprKILL on Fedora.'))
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('install', 'update', 'reinstall', 'restore', 'uninstall', 'backup', 'doctor'):
        item = commands.add_parser(action)
        item.add_argument('--dry-run', action='store_true')
        if action in ('install', 'update', 'reinstall'):
            item.add_argument('--theme', choices=Design().themes)
            item.add_argument('--offline', action='store_true')
        if action in ('uninstall', 'restore'):
            item.add_argument('--offline', action='store_true')
            item.add_argument('--list', action='store_true')
            if action == 'restore':
                item.add_argument('--snapshot')
    args = parser.parse_args()
    home, roots = deployment.locations()
    if os.geteuid() == 0:
        raise ValueError(_('Run the Fedora installer as your desktop user. DNF and the optional SDDM theme use sudo separately.'))
    if args.action == 'doctor':
        check_dependencies(home, roots)
        print(*REQUIRED, sep='\n')
        return
    if args.action in ('install', 'update', 'reinstall'):
        check_dependencies(home, roots)
        if args.dry_run:
            deployment.install(home, roots, 'native', dry=True, custom_files=planned(home, roots, args.action == 'reinstall'), scope=SCOPE)
            return
    with locked(home, roots):
        if args.action == 'backup':
            files, original = content(home, roots)
            if args.dry_run:
                print(*files, sep='\n')
            else:
                create_snapshot(home, roots, files)
            return
        if args.action in ('restore', 'uninstall'):
            snapshot = getattr(args, 'snapshot', None)
            if snapshot:
                backup = restore_snapshot(home, roots, snapshot, args.dry_run)
                if backup and not args.offline:
                    try:
                        refresh_live(home)
                    except BaseException:
                        deployment.restore(backup, home, rollback=True)
                        refresh_live(home)
                        raise
                return
            entries = manifests(home, roots)
            if args.list:
                print(*(path.name for path, manifest in entries), sep='\n')
                return
            if not entries:
                raise ValueError(_('No unrestored backup found'))
            if not args.dry_run and not args.offline and os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
                subprocess.run(['systemctl', '--user', 'stop', 'hyprkill-power.timer'], timeout=15)
            for path, manifest in entries if args.action == 'uninstall' and not args.dry_run else entries[:1]:
                deployment.restore(path, home, dry=args.dry_run)
            if not args.dry_run and not args.offline:
                refresh_live(home)
            return
        desired = planned(home, roots, args.action == 'reinstall')
        backup = deployment.install(home, roots, 'native', custom_files=desired, scope=SCOPE)
        try:
            native_check(roots['config'] / 'hypr/hyprland.lua')
            runtime = roots['data'] / 'hyprkill/theme.py'
            executable = home / '.local/bin/hyprkill-theme'
            offline = dict(os.environ)
            if args.offline or not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
                offline.pop('HYPRLAND_INSTANCE_SIGNATURE', None)
            if args.theme:
                subprocess.run([str(executable), 'apply', args.theme], env=offline, check=True, timeout=55)
            else:
                subprocess.run([sys.executable, '-B', str(runtime), 'init'], check=True, timeout=55)
                if not args.offline:
                    refresh_live(home)
            if args.theme and not args.offline and os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
                subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True, timeout=15)
                subprocess.run(['systemctl', '--user', 'try-restart', 'waybar.service', 'swaync.service', 'hypridle.service'], check=True, timeout=20)
        except BaseException:
            if backup:
                deployment.restore(backup, home, rollback=True)
                if not args.offline:
                    refresh_live(home)
            raise


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
