"""Collect repeatable, separately labelled Linux desktop workloads."""

import argparse
import csv
from datetime import datetime, timezone
from html import escape
import hashlib
from http.client import HTTPConnection, HTTPException
import json
import math
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import time
from urllib.parse import unquote, urlsplit

from hyprixe_i18n import _
from metrics import cpu_busy, cpu_details, fields, process_stat, read, snapshot
from gpu import topology
from power import read_settings, state_root, system_profile

SCENARIOS = ('boot', 'idle', 'kitty', 'brave-one-light', 'brave-five-light',
             'brave-web-apps', 'brave-codex', 'video-1080p', 'dolphin', 'compilation',
             'profile-switch', 'external-display', 'suspend-resume')
FIXTURES = ('dispatch', 'inventory', 'field-notes', 'manual', 'schedule')
CHALLENGE = {'A': 'idle', 'B': 'brave-five-light', 'C': 'brave-codex',
             'D': 'codex-active', 'E': 'brave-web-apps', 'F': 'compilation'}
COLUMNS = ('scenario', 'condition', 'series', 'elapsed_s', 'ram_mib', 'ram_p95_mib',
           'ram_peak_mib', 'swap_mib', 'swap_peak_mib', 'swap_growth_kib', 'cpu_pct',
           'battery_delta_w', 'brave_pss_mib', 'codex_pss_mib', 'sampled_pids', 'visible_pids',
           'workload_observed', 'system_major_faults', 'desktop_profile_changed')
COMPARE_METRICS = ('ram_mib', 'ram_p95_mib', 'ram_peak_mib', 'swap_mib', 'cpu_pct',
                   'battery_delta_w', 'brave_pss_mib', 'codex_pss_mib')
TARGET_KIB = 2048 * 1024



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


def sample(seconds, step, pss=True, observe=None):
    start = time.monotonic()
    offsets = (*range(0, seconds, step), seconds)
    samples = []
    for offset in offsets:
        time.sleep(max(0, start + offset - time.monotonic()))
        elapsed = time.monotonic() - start
        reading = dict(snapshot(pss=pss and offset == seconds), elapsed_s=elapsed,
                       desktop_profile=read_settings()['profile'])
        if observe is not None:
            reading['workload_observed'] = observe()
        if offset in (0, seconds):
            reading['cpu_details'] = cpu_details()
        samples.append(reading)
    return samples


def summary(scenario, condition, series, samples, same_display=True):
    first, last = samples[0], samples[-1]
    def pss_for(name):
        total = sum(row['pss_kib'] for row in last.get('processes', [])
                    if (row['name'] or '') == name)
        return round(total / 1024, 2) if total else None
    ram = sorted(item['ram_used_kib'] for item in samples)
    swap = [item['swap_used_kib'] for item in samples]
    return dict(scenario=scenario, condition=condition, series=series,
                elapsed_s=round(last['elapsed_s'], 2),
                ram_mib=round(statistics.median(ram) / 1024, 2),
                ram_p95_mib=round(ram[math.ceil(.95 * len(ram)) - 1] / 1024, 2),
                ram_peak_mib=round(ram[-1] / 1024, 2),
                swap_mib=round(statistics.median(swap) / 1024, 2),
                swap_peak_mib=round(max(swap) / 1024, 2),
                swap_growth_kib=max(swap) - swap[0],
                cpu_pct=cpu_busy(first, last), battery_delta_w=energy(samples) if same_display else None,
                brave_pss_mib=pss_for('brave'), codex_pss_mib=pss_for('codex'),
                sampled_pids=last.get('sampled_pids'), visible_pids=last.get('visible_pids'),
                system_major_faults=(last['major_faults_total'] - first['major_faults_total']
                                     if all(item.get('major_faults_total') is not None
                                            for item in (first, last)) else None),
                workload_observed=(all(item.get('workload_observed') is True for item in samples)
                                   if 'workload_observed' in first else None))


def fixture_html(name):
    label = name.replace('-', ' ').title()
    return (f'<!doctype html><meta charset="utf-8"><title>{label}</title>'
            f'<h1>{label}</h1><p>HyprKILL local benchmark fixture.</p>'
            '<ul>' + ''.join(f'<li>{label} {i}</li>' for i in range(1, 21)) + '</ul>')


def fixtures(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for name in FIXTURES:
        path = directory / (name + '.html')
        path.write_text(fixture_html(name), encoding='utf-8')
    return [(directory / (name + '.html')).resolve().as_uri() for name in FIXTURES]


def canonical_fixtures(pages):
    expected = {name + '.html': fixture_html(name) for name in FIXTURES}
    found = {}
    try:
        for url in pages:
            parsed = urlsplit(url)
            if parsed.scheme != 'file' or parsed.netloc or parsed.query or parsed.fragment:
                return False
            path = Path(unquote(parsed.path))
            found[path.name] = path.read_text(encoding='utf-8')
    except (OSError, ValueError):
        return False
    return len(pages) == len(expected) and found == expected


def kitty_terminal(proc, pid):
    node = proc / str(pid)
    try:
        if not str((node / 'fd/0').readlink()).startswith('/dev/pts/'):
            return False
    except OSError:
        return False
    visited = {pid}
    while pid := fields(read(node / 'status') or '').get('PPid'):
        if pid in visited:
            break
        visited.add(pid)
        node = proc / str(pid)
        if read(node / 'comm') == 'kitty':
            return True
    return False


def observation(brave_pid, codex_pid, port, pages, proc=Path('/proc')):
    expected = {pid: (name, process_stat(proc / str(pid)).get('start_ticks'))
                for pid, name in ((brave_pid, 'brave'), (codex_pid, 'codex')) if pid is not None}

    def observe():
        for pid, (name, start) in expected.items():
            entry = proc / str(pid)
            current = process_stat(entry)
            if (start is None or start != current.get('start_ticks') or read(entry / 'comm') != name
                    or current.get('state') in ('T', 't', 'Z', 'X')):
                return False
        if codex_pid and not kitty_terminal(proc, codex_pid):
            return False
        if not port:
            return True
        try:
            windows = json.loads(command('hyprctl', '-j', 'clients') or '[]')
            if not any(window.get('mapped') and window.get('pid') == brave_pid for window in windows):
                return False
            args = (proc / str(brave_pid) / 'cmdline').read_bytes().split(b'\0')
            if any(item.split(b'=', 1)[0] in (
                    b'--headless', b'--no-sandbox', b'--disable-setuid-sandbox',
                    b'--disable-web-security', b'--disable-site-isolation-trials',
            ) for item in args):
                return False
            if f'--remote-debugging-port={port}'.encode() not in args or not any(
                    item.startswith(b'--user-data-dir=') for item in args):
                return False
            client = HTTPConnection('127.0.0.1', port, timeout=2)
            try:
                client.request('GET', '/json/list')
                response = client.getresponse()
                if response.status != 200:
                    return False
                payload = response.read(131073)
            finally:
                client.close()
            if len(payload) > 131072:
                return False
            tabs = json.loads(payload)
            opened = [tab['url'] for tab in tabs if tab.get('type') == 'page' and tab.get('title')]
            return sorted(opened) == sorted(pages)
        except (OSError, HTTPException, KeyError, TypeError, ValueError, AttributeError):
            return False
    return observe


def challenge_verdict(result):
    context = result['context']
    raw = result['samples']
    if (context.get('challenge') != 'C' or not context.get('session_visible')
            or len(context.get('local_page_sha256', {})) != len(FIXTURES)
            or context.get('settle', 0) < 300 or context.get('step', math.inf) > 5
            or len(raw) < 3 or len(raw) != len(result['series'])
            or not all(row['workload_observed'] is True and row['elapsed_s'] >= 300
                       for row in result['series'])):
        return None
    peak = max(item['ram_used_kib'] for series in raw for item in series)
    swap_growth = max(row['swap_growth_kib'] for row in result['series'])
    return {'observed_within_budget': peak <= TARGET_KIB and swap_growth == 0,
            'observed_within_decimal_budget': peak * 1024 <= 2_000_000_000 and swap_growth == 0,
            'peak_kib': peak, 'target_kib': TARGET_KIB, 'swap_growth_kib': swap_growth}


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
        + ''.join(cells((row.get(key) for key in COLUMNS), 'td') for row in rows) + '</table>',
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
    result = {}
    if any(row.get('desktop_profile_changed') for data in (left, right) for row in data['series']):
        raise ValueError(_('Benchmark conditions differ or fewer than three series are available.'))
    for metric in COMPARE_METRICS:
        values = [[row.get(metric) for row in data['series']] for data in (left, right)]
        if all(value is not None for group in values for value in group):
            before, after = map(statistics.median, values)
            result[metric] = {'before': before, 'after': after, 'reduction': round(before - after, 3)}
    return result


def register(parser):
    actions = parser.add_subparsers(dest='action')
    for action in ('idle', 'energy', 'browser', 'startup', 'screening', 'challenge'):
        item = actions.add_parser(action)
        item.add_argument('--scenario', choices=CHALLENGE if action == 'challenge' else SCENARIOS)
        item.add_argument('--seconds', type=int, default=300 if action in ('energy', 'challenge') else 60)
        item.add_argument('--step', type=int, default=5 if action == 'challenge' else 10)
        item.add_argument('--series', type=int, default=3)
        item.add_argument('--settle', type=int, default=300 if action == 'challenge' else 60)
        item.add_argument('--condition')
        item.add_argument('--output', type=Path)
        if action == 'browser':
            item.add_argument('--fixtures', type=Path)
        if action in ('browser', 'challenge', 'energy'):
            item.add_argument('--page', action='append', default=[])
        if action in ('challenge', 'energy'):
            item.add_argument('--brave-pid', type=int)
            item.add_argument('--codex-pid', type=int)
            item.add_argument('--brave-devtools-port', type=int)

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
    auth = args.action == 'challenge'
    if auth and (args.scenario is None or args.seconds < 300 or args.step > 5 or args.settle < 300):
        raise ValueError(_('Invalid arguments'))
    scenario = CHALLENGE[args.scenario] if auth else args.scenario or {
        'energy': 'idle', 'browser': 'brave-five-light', 'startup': 'boot',
        'idle': 'idle', 'screening': 'idle'}[args.action]
    pages = getattr(args, 'page', [])
    if args.action == 'browser' and (
            (scenario == 'brave-one-light' and len(pages) != 1)
            or (scenario == 'brave-five-light' and len(pages) != 5) or not pages):
        raise ValueError(_('Record the exact browser pages with --page.'))
    observe = None
    if args.action in ('challenge', 'energy'):
        local = auth and args.scenario in ('B', 'C', 'D') or (
            args.action == 'energy' and scenario in ('brave-five-light', 'brave-codex'))
        web = auth and args.scenario == 'E' or args.action == 'energy' and scenario == 'brave-web-apps'
        needs_codex = (auth and args.scenario in ('C', 'D', 'E', 'F')
                       or args.action == 'energy' and scenario in ('brave-codex', 'brave-web-apps'))
        needs_brave = local or web or auth and args.scenario == 'F'
        port = args.brave_devtools_port
        if ((local and not canonical_fixtures(pages))
                or (web and (len(pages) != 5 or any(urlsplit(url).scheme != 'https' for url in pages)))
                or (needs_brave and (not args.brave_pid or args.brave_pid < 1))
                or (needs_codex and (not args.codex_pid or args.codex_pid < 1))
                or ((local or web or port) and (not args.brave_pid or not port or not 1 <= port <= 65535))):
            raise ValueError(_('Invalid arguments'))
        if args.brave_pid or args.codex_pid:
            observe = observation(args.brave_pid, args.codex_pid, port, pages)
        elif auth and args.scenario == 'A':
            observe = lambda: not any(
                read(node / 'comm') in ('brave', 'codex')
                for node in Path('/proc').iterdir() if node.name.isdecimal())
        if observe:
            if not observe():
                raise ValueError(_('Invalid arguments'))
    root = args.output or (state_root() / 'benchmarks' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    before_display = display()
    if auth and before_display is None:
        raise ValueError(_('Invalid arguments'))
    gpu_before = topology()
    page_hashes = {}
    for url in pages:
        parsed = urlsplit(url)
        if parsed.scheme == 'file' and not parsed.netloc:
            page_hashes[url] = hashlib.sha256(Path(unquote(parsed.path)).read_bytes()).hexdigest()
    context = {'condition': args.condition, 'pages': pages, 'local_page_sha256': page_hashes, 'display': before_display,
               'challenge': args.scenario if auth else None, 'architecture': platform.machine(),
               'kernel': platform.release(), 'session_type': os.environ.get('XDG_SESSION_TYPE'),
               'seconds': args.seconds, 'step': args.step, 'settle': args.settle,
               'session_visible': before_display is not None, 'brave': command('brave-browser', '--version') if pages else None}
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
        samples = sample(args.seconds, args.step, observe=observe)
        end_display = display()
        result['gpu_after'] = topology()
        before_backlight = samples[0]['backlight']
        if 'backlight' not in context:
            context['backlight'] = before_backlight
        if before_backlight != context['backlight']:
            raise ValueError(_('Benchmark conditions differ or fewer than three series are available.'))
        same_environment = (before_display is not None and before_display == end_display
                            and all(item['desktop_profile'] == result['desktop_profile'] for item in samples))
        row = summary(scenario, args.condition, series, samples, same_environment)
        if (auth or observe) and not same_environment:
            row['workload_observed'] = False
        row['desktop_profile_changed'] = any(
            item['desktop_profile'] != result['desktop_profile'] for item in samples)
        result['series'].append(row)
        result['samples'].append(samples)
        if auth:
            result['challenge_verdict'] = challenge_verdict(result)
        (root / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        write_reports(root, result['series'])
        if args.action == 'energy' and (row['battery_delta_w'] is None or row['workload_observed'] is False):
            raise ValueError(_('Energy series invalid. Check battery discharge and display settings.'))
    print(root / 'result.json')
