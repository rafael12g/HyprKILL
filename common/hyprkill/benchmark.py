"""Collect repeatable, separately labelled Linux desktop workloads."""

import argparse
import csv
from datetime import datetime, timezone
from html import escape
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import time
from urllib.parse import unquote, urlsplit

from hyprixe_i18n import _
from metrics import cpu_busy, cpu_details, snapshot
from gpu import topology
from power import read_settings, state_root, system_profile

SCENARIOS = ('boot', 'idle', 'kitty', 'brave-one-light', 'brave-five-light',
             'brave-web-apps', 'brave-codex', 'video-1080p', 'dolphin', 'compilation',
             'profile-switch', 'external-display', 'suspend-resume')
FIXTURES = ('dispatch', 'inventory', 'field-notes', 'manual', 'schedule')
COLUMNS = ('scenario', 'condition', 'series', 'elapsed_s', 'ram_mib', 'swap_mib',
           'cpu_pct', 'battery_delta_w', 'brave_pss_mib', 'sampled_pids', 'visible_pids')


def energy(samples):
    first, last = samples[0], samples[-1]
    elapsed = last['elapsed_s'] - first['elapsed_s']
    batteries = first['batteries']
    if elapsed < 300 or not batteries or any(
        item['batteries'].keys() != batteries.keys()
        or any(bat['status'] != 'Discharging' or bat['remaining_uwh'] is None
               for bat in item['batteries'].values())
        or item['backlight'] != first['backlight'] for item in samples
    ):
        return None
    loss = sum(batteries[name]['remaining_uwh'] - last['batteries'][name]['remaining_uwh']
               for name in batteries)
    return round(loss * 3600 / (1e6 * elapsed), 3) if loss > 0 else None


def command(*args):
    try:
        return subprocess.check_output(args, text=True, timeout=10, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def display():
    monitors = command('hyprctl', '-j', 'monitors')
    if not monitors:
        return None
    try:
        return [{key: item.get(key) for key in ('name', 'width', 'height', 'refreshRate', 'scale')}
                for item in json.loads(monitors)]
    except (ValueError, TypeError, AttributeError):
        return None


def sample(seconds, step, pss=True):
    start = time.monotonic()
    offsets = (*range(0, seconds, step), seconds)
    samples = []
    for offset in offsets:
        time.sleep(max(0, start + offset - time.monotonic()))
        elapsed = time.monotonic() - start
        reading = dict(snapshot(pss=pss and offset == seconds), elapsed_s=elapsed)
        if offset in (0, seconds):
            reading['cpu_details'] = cpu_details()
        samples.append(reading)
    return samples


def summary(scenario, condition, series, samples, same_display=True):
    first, last = samples[0], samples[-1]
    pss = sum(row['pss_kib'] for row in last.get('processes', [])
              if (row['name'] or '').startswith('brave'))
    return dict(scenario=scenario, condition=condition, series=series,
                elapsed_s=round(last['elapsed_s'], 2),
                ram_mib=round(statistics.median(item['ram_used_kib'] for item in samples) / 1024, 2),
                swap_mib=round(statistics.median(item['swap_used_kib'] for item in samples) / 1024, 2),
                cpu_pct=cpu_busy(first, last), battery_delta_w=energy(samples) if same_display else None,
                brave_pss_mib=round(pss / 1024, 2) if pss else None,
                sampled_pids=last.get('sampled_pids'), visible_pids=last.get('visible_pids'))


def fixtures(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for title in FIXTURES:
        path = directory / (title + '.html')
        label = title.replace('-', ' ').title()
        path.write_text(f'<!doctype html><meta charset="utf-8"><title>{label}</title>'
                        f'<h1>{label}</h1><p>HyprKILL local benchmark fixture.</p>'
                        '<ul>' + ''.join(f'<li>{label} {i}</li>' for i in range(1, 21)) + '</ul>',
                        encoding='utf-8')
    return [(directory / (name + '.html')).resolve().as_uri() for name in FIXTURES]


def write_reports(root, rows):
    with (root / 'summary.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    def cells(row, tag):
        return '<tr>' + ''.join(f'<{tag}>{escape(str(value if value is not None else "—"))}</{tag}>'
                               for value in row) + '</tr>'
    (root / 'report.html').write_text(
        '<!doctype html><meta charset="utf-8"><title>HyprKILL</title><style>'
        'body{font:1rem system-ui;background:#191919;color:#eee;margin:2rem}'
        'td,th{text-align:left;padding:.6rem;border-bottom:1px solid #666}'
        '</style><h1>HyprKILL</h1><table>' + cells(COLUMNS, 'th')
        + ''.join(cells((row[key] for key in COLUMNS), 'td') for row in rows) + '</table>',
        encoding='utf-8')


def document(path):
    result = json.loads(path.read_text(encoding='utf-8'))
    if result.get('schema') != 1 or not result.get('series'):
        raise ValueError(_('Invalid arguments'))
    return result


def compare(left, right):
    if (left['context'] != right['context'] or len(left['series']) < 3 or len(right['series']) < 3
            or left['series'][0]['scenario'] != right['series'][0]['scenario']):
        raise ValueError(_('Benchmark conditions differ or fewer than three series are available.'))
    metrics = ('ram_mib', 'swap_mib', 'cpu_pct', 'battery_delta_w', 'brave_pss_mib')
    result = {}
    for metric in metrics:
        values = [[row[metric] for row in data['series']] for data in (left, right)]
        if all(value is not None for group in values for value in group):
            before, after = map(statistics.median, values)
            result[metric] = {'before': before, 'after': after, 'reduction': round(before - after, 3)}
    return result


def register(parser):
    actions = parser.add_subparsers(dest='action')
    for action in ('idle', 'energy', 'browser', 'startup'):
        item = actions.add_parser(action)
        item.add_argument('--scenario', choices=SCENARIOS)
        item.add_argument('--seconds', type=int, default=300 if action == 'energy' else 60)
        item.add_argument('--step', type=int, default=10)
        item.add_argument('--series', type=int, default=3)
        item.add_argument('--settle', type=int, default=60)
        item.add_argument('--condition')
        item.add_argument('--output', type=Path)
        if action == 'browser':
            item.add_argument('--fixtures', type=Path)
            item.add_argument('--page', action='append', default=[])
    item = actions.add_parser('compare')
    item.add_argument('before', type=Path)
    item.add_argument('after', type=Path)
    actions.add_parser('report').add_argument('result', type=Path)


def run(args):
    if args.action == 'compare':
        print(json.dumps(compare(document(args.before), document(args.after)), indent=2))
        return
    if args.action == 'report':
        write_reports(args.result.parent, document(args.result)['series'])
        return
    if args.action is None:
        return
    if args.action == 'browser' and args.fixtures:
        print('\n'.join(fixtures(args.fixtures)))
        return
    if (not args.condition or args.seconds < 1 or args.step < 1 or args.series < 1 or args.settle < 0
            or args.action == 'energy' and args.seconds < 300):
        raise ValueError(_('Invalid arguments'))
    scenario = args.scenario or {'energy': 'idle', 'browser': 'brave-five-light',
                                'startup': 'boot', 'idle': 'idle'}[args.action]
    pages = []
    if args.action == 'browser':
        pages = args.page
        if ((scenario == 'brave-one-light' and len(pages) != 1)
                or (scenario == 'brave-five-light' and len(pages) != 5)
                or not pages):
            raise ValueError(_('Record the exact browser pages with --page.'))
    root = args.output or (state_root() / 'benchmarks' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    before_display = display()
    gpu_before = topology()
    page_hashes = {}
    for url in pages:
        parsed = urlsplit(url)
        if parsed.scheme == 'file' and not parsed.netloc:
            page_hashes[url] = hashlib.sha256(Path(unquote(parsed.path)).read_bytes()).hexdigest()
    context = {'condition': args.condition, 'pages': pages, 'local_page_sha256': page_hashes, 'display': before_display,
               'kernel': platform.release(), 'session_type': os.environ.get('XDG_SESSION_TYPE'),
               'seconds': args.seconds, 'step': args.step, 'settle': args.settle,
               'session_visible': before_display is not None, 'brave': command('brave-browser', '--version') if args.action == 'browser' else None}
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        active_profile = system_profile()
    except (OSError, subprocess.SubprocessError):
        active_profile = None
    result = {'schema': 1, 'context': context, 'series': [], 'samples': [],
              'desktop_profile': read_settings()['profile'], 'system_profile': active_profile,
              'gpu_before': gpu_before, 'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
    if args.action == 'startup':
        result['startup'] = {scope: command('systemd-analyze', *options, 'time')
                             for scope, options in (('system', ()), ('user', ('--user',)))}
    result['programs'] = {name: bool(shutil.which(name)) for name in ('brave-browser', 'kitty', 'hyprctl')}
    for series in range(1, args.series + 1):
        time.sleep(args.settle)
        samples = sample(args.seconds, args.step)
        end_display = display()
        result['gpu_after'] = topology()
        before_backlight = samples[0]['backlight']
        if 'backlight' not in context:
            context['backlight'] = before_backlight
        if before_backlight != context['backlight']:
            raise ValueError(_('Benchmark conditions differ or fewer than three series are available.'))
        row = summary(scenario, args.condition, series, samples,
                      before_display is not None and before_display == end_display)
        result['series'].append(row)
        result['samples'].append(samples)
        (root / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        write_reports(root, result['series'])
        if args.action == 'energy' and row['battery_delta_w'] is None:
            raise ValueError(_('Energy series invalid. Check battery discharge and display settings.'))
    print(root / 'result.json')
