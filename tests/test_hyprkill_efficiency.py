"""Hardware-independent regression checks for the HyprKILL overlay."""

import contextlib
import io
import json
import os
import shutil
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / name) for name in ('common/hyprkill', 'common/theme',
                                           'common/locale', 'profiles/fedora/install')]
import benchmark
import browser
import cleanup
import gpu
import power


class EfficiencyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_energy_requires_duration_discharge_and_unchanged_brightness(self):
        def sample(seconds, energy, status='Discharging'):
            return {'elapsed_s': seconds, 'backlight': {'panel': {'actual': 50}},
                    'batteries': {'BAT1': {'status': status, 'remaining_uwh': energy}}}
        first, last = sample(0, 20_000_000), sample(360, 19_200_000)
        self.assertEqual(benchmark.energy([first, last]), 8)
        self.assertIsNone(benchmark.energy([first, sample(299, 19_200_000)]))
        self.assertIsNone(benchmark.energy([first, sample(300, 19_200_000, 'Charging'), last]))
        last['backlight']['panel']['actual'] = 51
        self.assertIsNone(benchmark.energy([first, last]))

    def test_fixture_urls_are_distinct_and_report_escapes_text(self):
        urls = benchmark.fixtures(self.root / 'pages')
        self.assertEqual(len(set(urls)), 5)
        row = dict.fromkeys(benchmark.COLUMNS)
        row['condition'] = '<script>alert(1)</script>'
        benchmark.write_reports(self.root, [row])
        report = (self.root / 'report.html').read_text()
        self.assertIn('&lt;script&gt;', report)
        self.assertNotIn('<script>', report)

    def test_gpu_topology_uses_pci_and_refuses_connected_secondary(self):
        drm = self.root / 'drm'
        drm.mkdir()
        for index, pci in enumerate(('0000:00:02.0', '0000:03:00.0'), 1):
            device = self.root / pci
            (device / 'power').mkdir(parents=True)
            (device / 'vendor').write_text('0x8086')
            (device / 'power/control').write_text('auto')
            (device / 'power/runtime_status').write_text('active')
            (device / 'driver').symlink_to('/drivers/i915')
            card = drm / f'card{index}'
            card.mkdir()
            (card / 'device').symlink_to(device)
        for name, state, active in (('card1-eDP-1', 'connected', 'enabled'),
                                    ('card2-HDMI-A-1', 'disconnected', 'disabled')):
            connector = drm / name
            connector.mkdir()
            (connector / 'status').write_text(state)
            (connector / 'enabled').write_text(active)
        devices = gpu.topology(drm)
        primary = gpu.panel_gpu(devices)
        self.assertEqual(primary['pci'], '0000:00:02.0')
        self.assertEqual(primary['runtime_control'], 'auto')
        self.assertEqual(primary['runtime_status'], 'active')
        with patch.dict('os.environ', XDG_STATE_HOME=str(self.root / 'state')):
            config = self.root / 'config'
            env = config / 'uwsm/env-hyprland'
            env.parent.mkdir(parents=True)
            env.write_text('export KEEP=1\n')
            gpu.configure('eco', True, config, devices)
            first = env.read_text()
            gpu.configure('eco', True, config, devices)
            self.assertEqual(env.read_text(), first)
            gpu.configure('restore', True, config, devices)
            self.assertEqual(env.read_text(), 'export KEEP=1\n')
        (drm / 'card2-HDMI-A-1/status').write_text('connected')
        self.assertIsNone(gpu.panel_gpu(gpu.topology(drm)))

    def test_brave_changes_only_allowlisted_keys_and_restores(self):
        path = self.root / 'Local State'
        backup = self.root / 'backup.json'
        path.write_text(json.dumps({'background_mode': {'enabled': True}, 'profile': {'name': 'work'}}))
        with patch('browser.assert_closed'):
            browser.change(self.root, backup, {**browser.PROFILES['eco'], browser.BACKGROUND: False})
            browser.change(self.root, backup, browser.PROFILES['balanced'])
            value = json.loads(path.read_text())
            self.assertEqual(browser.setting(value, browser.AGGRESSIVENESS)['value'], 1)
            value['profile']['name'] = 'work-updated'
            path.write_text(json.dumps(value))
            browser.change(self.root, backup)
        value = json.loads(path.read_text())
        self.assertEqual(value['profile']['name'], 'work-updated')
        self.assertTrue(value['background_mode']['enabled'])
        self.assertFalse(browser.setting(value, browser.MEMORY)['present'])
        self.assertFalse(backup.exists())

    def test_brave_refuses_symlink_and_live_profile_lock(self):
        target = self.root / 'target'
        target.write_text('{}')
        state = self.root / 'Local State'
        state.symlink_to(target)
        with self.assertRaises(ValueError):
            browser.change(self.root, self.root / 'backup', browser.PROFILES['eco'])
        state.unlink()
        state.write_text('{}')
        (self.root / 'SingletonLock').symlink_to('other-host-42')
        with self.assertRaises(ValueError):
            browser.change(self.root, self.root / 'backup', browser.PROFILES['eco'])

    def test_dnf_rejects_protected_or_unexpected_actions(self):
        document = {'version': '1.0', 'rpms': [{'nevra': 'gnome-software-51-1.x86_64', 'action': 'Remove'}]}
        self.assertEqual(cleanup.validate_transaction(document, ['gnome-software']),
                         ['gnome-software-51-1.x86_64'])
        for nevra, action in [('polkit-1-2.x86_64', 'Remove'), ('gnome-software-51-1.x86_64', 'Install')]:
            document['rpms'][0] = {'nevra': nevra, 'action': action}
            with self.assertRaises(ValueError):
                cleanup.validate_transaction(document, ['gnome-software'])

    def test_system_profile_requires_readback(self):
        with patch('power.run', side_effect=["(<'balanced'>,)", '()', "(<'balanced'>,)", '()']):
            self.assertIsNone(power.system_profile('power-saver'))
        with patch('power.run', side_effect=["(<'balanced'>,)", '()', "(<'power-saver'>,)"]):
            self.assertEqual(power.system_profile('power-saver'), 'power-saver')

    def test_isolated_deploy_update_and_restore(self):
        from hyprkill_deploy import SCOPE, content, deployment, restore_snapshot

        home = self.root
        roots = {name: home / name for name in ('config', 'data', 'cache', 'state')}
        files, original = content(home, roots)
        entry = roots['data'] / 'hyprkill/cli.py'
        with contextlib.redirect_stdout(io.StringIO()):
            deployment.install(home, roots, 'native', custom_files=original, scope='fedora')
            installed = deployment.install(home, roots, 'native', custom_files=files, scope=SCOPE)
            self.assertIsNotNone(installed)
            self.assertTrue(entry.is_file())
            from wlogout_checks import validate
            validate(roots['config'], theme_dir=roots['cache'] / 'hyprkill/theme/current')
            config = roots['config'] / 'hypr/rofi'
            self.assertIn('font: "Noto Sans 11";',
                          (config / 'themes/Frosted-Glass-Common.rasi').read_text())
            self.assertIn("'suspend': ['systemctl', 'suspend']",
                          (home / '.local/bin/hyprixe-session').read_text())

            with patch.dict('os.environ', XDG_DATA_HOME=str(roots['data']),
                            XDG_CONFIG_HOME=str(roots['config']), XDG_STATE_HOME=str(roots['state'])):
                from cli import main
                self.assertIsNone(main(['gpu', 'status']))
            from theme import Theme
            render_env = {'HOME': str(home), **{f'XDG_{key.upper()}_HOME': str(path)
                                                for key, path in roots.items()}}
            launcher_env = os.environ | render_env
            launcher_env.pop('PYTHONPATH', None)
            launcher_env.pop('HYPRIXE_LOCALE_DIR', None)
            result = subprocess.run([str(home / '.local/bin/hyprkill'), 'version'],
                                    env=launcher_env, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            with patch.dict('os.environ', render_env):
                Theme().select(offline=True)
            if shutil.which('rofi'):
                for path in sorted(config.glob('config*.rasi')):
                    subprocess.run(['rofi', '-config', str(path), '-dump-theme'], check=True,
                                   stdout=subprocess.DEVNULL, timeout=15)
            try:
                import gi
                gi.require_version('Gtk', '3.0')
                from gi.repository import Gtk
            except (ImportError, ValueError):
                pass
            else:
                for path in (roots['config'] / 'wlogout/style.css',
                             roots['config'] / 'hypr/waybar/style/Frosted-Glass.css',
                             roots['data'] / 'themes/HyprKILL/gtk-3.0/gtk.css'):
                    Gtk.CssProvider().load_from_path(str(path))
            if shutil.which('Hyprland'):
                from hyprkill_deploy import native_check
                platform_home = {'HOME': str(home), 'XDG_CONFIG_HOME': str(roots['config']),
                                 'XDG_DATA_HOME': str(roots['data']), 'XDG_STATE_HOME': str(roots['state']),
                                 'XDG_CACHE_HOME': str(roots['cache'])}
                with patch.dict('os.environ', platform_home):
                    native_check(roots['config'] / 'hypr/hyprland.lua')

            self.assertIsNone(deployment.install(home, roots, 'native', custom_files=files, scope=SCOPE))
            state = roots['state'] / 'hyprkill'
            state.mkdir(parents=True, exist_ok=True)
            (state / 'backup-invalid.tar.gz').symlink_to('/etc/shadow')
            with self.assertRaises(ValueError):
                restore_snapshot(home, roots, 'backup-invalid.tar.gz', False)
            deployment.restore(installed, home)
            self.assertFalse(entry.exists())
