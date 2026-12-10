#!/usr/bin/env python3
"""Exercise a complete HyprKILL overlay in an isolated HOME."""

from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'profiles/fedora/install'))
import hyprkill_deploy as deploy
from engine import GTK_PARSER, KITTY_PARSER
from power import reconfigure
from wlogout_checks import validate as validate_wlogout


def run(*arguments):
    result = subprocess.run(arguments, text=True, capture_output=True, timeout=60)
    if result.returncode or result.stderr.strip():
        raise ValueError(f'{arguments[0]}: {result.stderr or result.stdout}')
    return result.stdout


def verify(home):
    home, roots = deploy.deployment.locations()
    config, data = roots['config'], roots['data']
    upstream = deploy.platform_payload(home, roots, 'native')
    deploy.deployment.install(home, roots, 'native', custom_files=upstream, scope='fedora')
    entry = config / 'hypr/hyprland.lua'
    previous = entry.read_bytes()
    backup = deploy.deployment.install(home, roots, 'native', custom_files=deploy.planned(home, roots), scope='hyprkill')
    command = [sys.executable, '-B', str(data / 'hyprkill/cli.py')]
    for theme in ('inferno', 'cold-steel', 'monochrome', 'industrial'):
        run(*command, 'theme', 'apply', theme)
    if shutil.which('wallust'):
        run(*command, 'theme', 'apply', 'dynamic')
    run(*command, 'theme', 'accent', '#555555')
    run(*command, 'theme', 'verify')
    state = roots['state'] / 'hyprkill/theme.json'
    snapshot = state.read_bytes()
    failed = subprocess.run([*command, 'theme', 'wallpaper', '/missing-hyprkill-image.jpg'],
                            capture_output=True, timeout=30)
    assert failed.returncode and state.read_bytes() == snapshot
    for profile in ('eco', 'balanced', 'performance'):
        reconfigure(profile=profile, offline=True)
        deploy.native_check(entry)
    for path in (config / 'hypr/rofi').rglob('*.rasi'):
        run('rofi', '-no-config', '-theme', str(path), '-dump-theme')
    cache = roots['cache'] / 'hyprkill/theme/current'
    validate_wlogout(config, theme_dir=cache)
    for path in (config / 'wlogout/style.css', config / 'swaync/style.css',
                 config / 'hypr/waybar/style.css', data / 'themes/HyprKILL/gtk-3.0/gtk.css'):
        run(sys.executable, '-c', GTK_PARSER, str(path))
    run('kitty', '+runpy', KITTY_PARSER, str(config / 'kitty/kitty.conf'))
    run('zsh', '-n', str(home / '.zshrc'), str(home / '.p10k.zsh'))
    for path in (config / 'Kvantum').rglob('*.svg'):
        ET.parse(path)
    assert deploy.deployment.install(home, roots, 'native', custom_files=deploy.planned(home, roots), scope='hyprkill') is None
    local = config / 'hypr/UserConfigs/user_keybinds.lua'
    local.write_text(local.read_text() + '\n-- test personal edit\n')
    assert local not in deploy.planned(home, roots)
    deploy.create_snapshot(home, roots, deploy.planned(home, roots))
    backup_file = next((roots['state'] / 'hyprkill').glob('backup-*.tar.gz'))
    deploy.restore_snapshot(home, roots, backup_file.name, dry=True)
    deploy.deployment.restore(backup, home)
    assert entry.read_bytes() == previous
    assert local.read_text().endswith('-- test personal edit\n')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='hyprkill-verify-') as name:
        home = Path(name)
        os.environ.update(HOME=name, XDG_CONFIG_HOME=name+'/.config', XDG_CACHE_HOME=name+'/.cache',
                          XDG_STATE_HOME=name+'/.local/state', XDG_DATA_HOME=name+'/.local/share',
                          HYPRIXE_LOCALE_DIR=str(ROOT / 'common/locale'), LANG='fr_FR.UTF-8')
        for variable in ('HYPRLAND_INSTANCE_SIGNATURE', 'WAYLAND_DISPLAY', 'DISPLAY', 'DBUS_SESSION_BUS_ADDRESS'):
            os.environ.pop(variable, None)
        with redirect_stdout(io.StringIO()):
            verify(home)
    print('PASS: overlay deployment, idempotence, themes, invalid-image rollback, restoration and native parsers')
