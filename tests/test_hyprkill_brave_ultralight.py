"""Check Brave Ultralight without reading or launching the real profile."""

import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / name) for name in ('common/hyprkill', 'common/theme', 'common/locale')]
import browser


class BraveUltralightTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.profile = self.root / 'test profile'
        self.profile.mkdir()
        self.state = self.profile / 'Local State'
        self.state.write_text('{}')
        self.journal = self.root / 'journal.json'
        self.settings = browser.PROFILES['ultralight']

    def test_preview_apply_and_restore_are_isolated_by_data_directory(self):
        config = self.root / 'config'
        state_home = self.root / 'state'
        normal = config / 'BraveSoftware' / 'Brave-Browser' / 'Local State'
        normal.parent.mkdir(parents=True)
        normal.write_text('{"profile":{"last_used":"Default"}}')
        other = self.root / 'second profile'
        other.mkdir()
        (other / 'Local State').write_text('{}')
        original_normal = normal.read_bytes()
        original = {'background_mode': {'enabled': True}, 'unrelated': {'preference': 1}}
        self.state.write_text(json.dumps(original))
        parser = argparse.ArgumentParser()
        browser.register(parser)

        def run(*options, profile=None):
            output = io.StringIO()
            if profile is not None:
                options = (*options, '--user-data-dir', str(profile))
            with contextlib.redirect_stdout(output):
                browser.run(parser.parse_args(options))
            return json.loads(output.getvalue())

        with patch.dict('os.environ', XDG_CONFIG_HOME=str(config), XDG_STATE_HOME=str(state_home)), \
             patch('browser.supported', return_value=True):
            preview = run('optimize', 'ultralight', profile=self.profile)
            self.assertEqual(preview['requested'], {
                browser.MEMORY: 2, browser.AGGRESSIVENESS: 2, browser.ENERGY: 2,
            })
            self.assertFalse(preview['restore_available'])
            self.assertFalse(state_home.exists())
            self.assertEqual(json.loads(self.state.read_text()), original)

            result = run('optimize', 'ultralight', '--apply', profile=self.profile)
            self.assertTrue(result['restore_available'])
            self.assertTrue(result['current'][browser.BACKGROUND]['value'])
            self.assertFalse(run('audit')['restore_available'])
            self.assertFalse(run('audit', profile=other)['restore_available'])
            result = run('optimize', 'ultralight', '--disable-background', '--apply', profile=self.profile)
            self.assertFalse(result['current'][browser.BACKGROUND]['value'])
            result = run('restore', '--apply', profile=self.profile)
            self.assertFalse(result['restore_available'])

        self.assertEqual(normal.read_bytes(), original_normal)
        self.assertEqual((other / 'Local State').read_text(), '{}')
        self.assertEqual(json.loads(self.state.read_text()), original)

    def test_second_apply_failure_can_be_restored_to_the_original_values(self):
        original = {'performance_tuning': {'high_efficiency_mode': {'state': 0}}}
        self.state.write_text(json.dumps(original))
        browser.change(self.profile, self.journal, browser.PROFILES['balanced'], isolated=True)
        atomic = browser.atomic

        def fail_on_local_state(path, data):
            if path == self.state:
                raise OSError('simulated failed Local State replacement')
            atomic(path, data)

        with patch('browser.atomic', side_effect=fail_on_local_state), self.assertRaises(OSError):
            browser.change(self.profile, self.journal, self.settings, isolated=True)

        browser.change(self.profile, self.journal, isolated=True)
        self.assertEqual(json.loads(self.state.read_text()), original)
        self.assertFalse(self.journal.exists())

    def test_restore_refuses_conflicts_without_overwriting_other_settings(self):
        browser.change(self.profile, self.journal, self.settings, isolated=True)
        document = json.loads(self.state.read_text())
        browser.set_setting(document, browser.ENERGY, {'present': True, 'value': 1})
        self.state.write_text(json.dumps(document))
        edited = self.state.read_bytes()
        journal = self.journal.read_bytes()

        with self.assertRaisesRegex(ValueError, browser.ENERGY):
            browser.change(self.profile, self.journal, isolated=True)
        self.assertEqual(self.state.read_bytes(), edited)
        self.assertEqual(self.journal.read_bytes(), journal)

    def test_separate_data_directory_uses_its_own_brave_lock(self):
        proc = self.root / 'proc'
        process = proc / '123'
        process.mkdir(parents=True)
        (process / 'comm').write_text('brave\n')
        with self.assertRaises(ValueError):
            browser.assert_closed(self.profile, proc)
        browser.assert_closed(self.profile, proc, isolated=True)

        (self.profile / 'SingletonLock').symlink_to('hostname-456')
        with self.assertRaises(ValueError):
            browser.change(self.profile, self.journal, self.settings, isolated=True)
        self.assertEqual(self.state.read_text(), '{}')
        self.assertFalse(self.journal.exists())

    def test_build_verification_requires_a_complete_preference_key(self):
        binary = self.root / 'brave'
        self.assertFalse(browser.supported(binary, self.settings))
        binary.write_bytes(b'\0'.join(key.encode() for key in self.settings) + b'_other\0')
        self.assertFalse(browser.supported(binary, self.settings))
        binary.write_bytes(b'\0'.join(key.encode() for key in self.settings) + b'\0')
        self.assertTrue(browser.supported(binary, self.settings))


if __name__ == '__main__':
    unittest.main()
