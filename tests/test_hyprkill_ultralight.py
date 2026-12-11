from pathlib import Path
import tempfile
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'common' / name) for name in ('hyprkill', 'theme', 'locale')]


class MemoryAuditTests(unittest.TestCase):
    def test_smaps_rollup_attribution_keeps_private_and_swap_separate(self):
        from metrics import process_memory
        with tempfile.TemporaryDirectory() as folder:
            proc = Path(folder)
            node = proc / '42'
            node.mkdir()
            (node / 'comm').write_text('brave\n')
            (node / 'status').write_text('PPid:\t1\n')
            (node / 'smaps_rollup').write_text(
                'Rss: 65 kB\nPss: 40 kB\nPrivate_Clean: 3 kB\nPrivate_Dirty: 12 kB\nSwapPss: 2 kB\n')
            result = process_memory(proc)
        row = result['processes'][0]
        self.assertEqual((row['ppid'], row['rss_kib'], row['pss_kib'], row['uss_kib'], row['swap_pss_kib']),
                         (1, 65, 40, 15, 2))

    def test_peak_and_p95_survive_export_summary(self):
        from benchmark import summary
        samples = [dict(elapsed_s=index, ram_used_kib=mib * 1024, swap_used_kib=0,
                        batteries={}, cpu_ticks=index + 10, cpu_idle_ticks=index)
                   for index, mib in enumerate([1200] * 19 + [2300])]
        row = summary('brave-codex', 'test', 1, samples)
        self.assertEqual(row['ram_mib'], 1200)
        self.assertEqual(row['ram_p95_mib'], 1200)
        self.assertEqual(row['ram_peak_mib'], 2300)


class ProfileTests(unittest.TestCase):
    def test_ultralight_prefers_sixty_hz(self):
        from power import PROFILES, panel_mode
        monitors = [{'name': 'eDP-1', 'width': 1920, 'height': 1080,
                     'availableModes': ['1920x1080@144.00Hz', '1920x1080@60.00Hz']}]
        self.assertEqual(PROFILES['ultralight'], 'power-saver')
        self.assertEqual(panel_mode(monitors, 'ultralight')['mode'], '1920x1080@60.00')

    def test_ultralight_retains_core_controls_and_slows_fallbacks(self):
        from bar import configuration
        from design import Design
        base = ROOT / 'common/config/hypr/waybar/configs/Frosted-Glass'
        ultra = configuration(base, {'profile': 'ultralight'}, Design().system)
        eco = configuration(base, {'profile': 'eco'}, Design().system)
        self.assertEqual(ultra['modules-right'], eco['modules-right'])
        self.assertGreater(ultra['custom/discharge']['interval'], eco['custom/discharge']['interval'])
        self.assertEqual(ultra['custom/notifications'], eco['custom/notifications'])


class ChallengeTests(unittest.TestCase):
    def test_strict_verdict_rejects_spike_workload_loss_and_swap_growth(self):
        from benchmark import challenge_verdict
        context = dict(challenge='C', session_visible=True, settle=300, step=5,
                       local_page_sha256=dict.fromkeys(range(5), 'hash'))
        row = dict(workload_observed=True, elapsed_s=300, swap_growth_kib=0)
        data = dict(context=context, series=[dict(row) for _ in range(3)],
                    samples=[[{'ram_used_kib': 2048 * 1024}] for _ in range(3)])
        self.assertTrue(challenge_verdict(data)['observed_within_budget'])
        data['samples'][0][0]['ram_used_kib'] += 1
        self.assertFalse(challenge_verdict(data)['observed_within_budget'])
        data['samples'][0][0]['ram_used_kib'] -= 1
        data['series'][1]['swap_growth_kib'] = 1
        self.assertFalse(challenge_verdict(data)['observed_within_budget'])
        data['series'][2]['workload_observed'] = False
        self.assertIsNone(challenge_verdict(data))

    def test_canonical_pages_require_every_fixture_unmodified(self):
        from benchmark import canonical_fixtures, fixtures
        with tempfile.TemporaryDirectory() as folder:
            pages = fixtures(Path(folder))
            self.assertTrue(canonical_fixtures(pages))
            self.assertFalse(canonical_fixtures(pages[:-1] + pages[:1]))
            (Path(folder) / 'dispatch.html').write_text('<html></html>')
            self.assertFalse(canonical_fixtures(pages))


class OptimizerTests(unittest.TestCase):
    def test_profile_journal_is_idempotent_and_restores_original_profile(self):
        from unittest.mock import patch
        from optimizer import change, status
        prefs = {'profile': 'eco'}

        def reconfigure(*, profile, sync_system, expected_profile):
            self.assertTrue(sync_system)
            self.assertEqual(prefs['profile'], expected_profile)
            prefs['profile'] = profile
            return dict(prefs)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch('optimizer.read_settings', side_effect=lambda: dict(prefs)):
                with patch('optimizer.reconfigure', side_effect=reconfigure) as apply:
                    self.assertEqual(change('apply', root)['desktop_profile'], 'ultralight')
                    self.assertEqual(status(root / 'optimizer.json')['before'], 'eco')
                    change('apply', root)
                    self.assertEqual(apply.call_count, 1)
                    self.assertEqual(change('restore', root)['desktop_profile'], 'eco')
                    self.assertIsNone(status(root / 'optimizer.json'))
                    self.assertEqual(apply.call_count, 2)


class BenchmarkComparisonTests(unittest.TestCase):
    def test_comparison_rejects_profile_change_inside_a_window(self):
        from benchmark import compare
        baseline = dict(context={}, series=[{'scenario': 'idle'} for _ in range(3)])
        candidate = dict(context={}, series=[{'scenario': 'idle'} for _ in range(3)])
        candidate['series'][1]['desktop_profile_changed'] = True
        with self.assertRaises(ValueError):
            compare(baseline, candidate)
