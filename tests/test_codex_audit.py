"""Fixture checks for read-only Codex attribution and config redaction."""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'common/hyprkill'))
import codex_audit


class CodexAuditTests(unittest.TestCase):
    def test_attribution_counts_nested_roots_and_their_helpers_once(self):
        rows = [
            {'pid': 10, 'ppid': 1, 'name': 'node', 'pss_kib': 10, 'rss_kib': 20, 'uss_kib': 5},
            {'pid': 11, 'ppid': 10, 'name': 'codex', 'pss_kib': 30, 'rss_kib': 50, 'uss_kib': 15},
            {'pid': 12, 'ppid': 11, 'name': 'mcp-fixture', 'pss_kib': 70, 'cgroup': 'shared'},
            {'pid': 13, 'ppid': 12, 'name': 'node', 'pss_kib': 20, 'rss_kib': 40, 'uss_kib': 10},
            {'pid': 14, 'ppid': 12, 'exe': 'chromium', 'pss_kib': 100, 'rss_kib': 150},
            {'pid': 15, 'ppid': 14, 'name': 'renderer', 'pss_kib': 30},
            {'pid': 16, 'ppid': 11, 'name': 'bash'},
            {'pid': 90, 'ppid': 1, 'name': 'chromium', 'pss_kib': 500, 'cgroup': 'shared'},
            {'pid': 91, 'ppid': 1, 'name': 'mcp-independent', 'pss_kib': 900},
        ]
        result = codex_audit.attribute_processes(rows, root_pids=[10, 11, 99])
        self.assertEqual(result['root_pids'], [10])
        self.assertEqual(result['missing_root_pids'], [99])
        self.assertEqual(result['process_count'], 7)
        self.assertEqual(result['totals'], {'pss_kib': 260, 'rss_kib': 260, 'uss_kib': 30})
        self.assertEqual(result['sampled'], {'pss_kib': 6, 'rss_kib': 4, 'uss_kib': 3})
        self.assertEqual(result['roles']['mcp']['totals']['pss_kib'], 90)
        self.assertEqual(result['roles']['browser']['totals']['pss_kib'], 130)
        self.assertEqual([row['pid'] for row in result['processes']], list(range(10, 17)))

    def test_legacy_and_empty_samples_keep_missing_memory_distinct_from_zero(self):
        result = codex_audit.attribute_processes([{'pid': 10, 'name': 'codex', 'pss_kib': 0}])
        self.assertEqual(result['root_pids'], [10])
        self.assertEqual(result['totals'], {'pss_kib': 0, 'rss_kib': None, 'uss_kib': None})

        result = codex_audit.attribute_processes([{'pid': 11, 'name': 'node', 'pss_kib': 400}])
        self.assertEqual(result['process_count'], 0)
        self.assertIsNone(result['totals']['pss_kib'])

    def test_config_uses_codex_home_and_omits_service_metadata_and_raw_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.toml'
            original = b"""
[agents]
enabled = true
max_concurrent_threads_per_session = 2
max_threads = "private-agent-value"
[agents.private-agent-id]
config_file = "/secret/agent/settings.toml"
[mcp_servers.private-mcp-id]
command = "/secret/executable"
args = ["private-mcp-argument"]
env = { TOKEN = "private-token" }
[mcp_servers.private-disabled-mcp-id]
url = "https://private.example.org"
enabled = false
[plugins._default]
enabled = true
[plugins."private-plugin-id@private-marketplace"]
enabled = true
[apps.private-app-id]
enabled = false
"""
            path.write_bytes(original)
            with patch.dict(os.environ, {'CODEX_HOME': directory}):
                result = codex_audit.audit_config()
            self.assertEqual(path.read_bytes(), original)
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['agents'], {'enabled': True, 'max_concurrent_threads_per_session': 2,
                                            'max_threads': None, 'custom_roles': 1})
        self.assertEqual(result['mcp_servers'], {'total': 2, 'explicitly_enabled': 0,
                                                'explicitly_disabled': 1, 'unspecified': 1})
        self.assertEqual(result['plugins']['total'], 1)
        self.assertEqual(result['apps']['explicitly_disabled'], 1)
        self.assertNotIn('private', json.dumps(result))
        self.assertNotIn('secret', json.dumps(result))

    def test_bad_config_reports_only_status(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'private-config.toml'
            self.assertEqual(codex_audit.audit_config(path), {'status': 'missing'})
            path.write_text('private-key = private-value')
            self.assertEqual(codex_audit.audit_config(path), {'status': 'invalid'})
            path.write_bytes(b'\xff')
            self.assertEqual(codex_audit.audit_config(path), {'status': 'invalid'})

    def test_config_requires_an_ordinary_user_owned_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'config-target.toml'
            target.write_text('')
            symlink = root / 'config-link.toml'
            symlink.symlink_to(target)
            fifo = root / 'config-fifo.toml'
            os.mkfifo(fifo)
            for path in (root, symlink, fifo):
                self.assertEqual(codex_audit.audit_config(path), {'status': 'unsupported_file'})
            with patch('codex_audit.os.getuid', return_value=target.stat().st_uid + 1):
                self.assertEqual(codex_audit.audit_config(target), {'status': 'unsupported_file'})
