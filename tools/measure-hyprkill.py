#!/usr/bin/env python3
"""Sample kernel counters and optional interactive-shell startup on Linux."""

import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common/hyprkill'))
from telemetry import discharge


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def number(path):
    value = read(path)
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def snapshot():
    from datetime import datetime
    stat = Path('/proc/stat').read_text().splitlines()
    cpu = list(map(int, stat[0].split()[1:9]))
    mem = {line.split(':', 1)[0]: int(line.split()[1])
           for line in Path('/proc/meminfo').read_text().splitlines()}
    procs = {line.split()[0]: int(line.split()[1]) for line in stat if line.startswith(('ctxt ', 'procs_running '))}
    batteries = {path.name: {'status': read(path / 'status'), 'full_uwh': number(path / 'energy_full'),
                             'remaining_uwh': number(path / 'energy_now')}
                 for path in Path('/sys/class/power_supply').glob('*') if read(path / 'type') == 'Battery'}
    temperature = [number(chip / 'temp1_input') for chip in Path('/sys/class/hwmon').glob('hwmon*')
                   if read(chip / 'name') == 'coretemp']
    gpu = {node.name: {'runtime_pm': read(node / 'device/power/runtime_status'),
                       'busy_pct': number(node / 'device/gpu_busy_percent')}
           for node in Path('/sys/class/drm').glob('card*') if node.name.removeprefix('card').isdigit()}
    return {'timestamp': datetime.now().astimezone().isoformat(timespec='seconds'),
            'cpu_ticks': sum(cpu), 'cpu_idle_ticks': cpu[3] + cpu[4],
            'ram_used_mib': round((mem['MemTotal'] - mem['MemAvailable']) / 1024, 1),
            'discharge_w': discharge(), 'batteries': batteries, 'gpu': gpu,
            'cpu_temperature_c': next((round(t / 1000, 1) for t in temperature if t is not None), None),
            'runnable': procs['procs_running'], 'context_switches': procs['ctxt']}


def startup(command):
    values = []
    for _trial in range(10):
        start = time.monotonic()
        subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=15, check=True)
        values.append(round((time.monotonic()-start)*1000,1))
    return {'median_ms': statistics.median(values), 'samples_ms': values}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario')
    parser.add_argument('--seconds', type=int, default=30)
    parser.add_argument('--step', type=int, default=5)
    parser.add_argument('--startup', action='store_true')
    args = parser.parse_args()
    if args.seconds < 1 or args.step < 1:
        parser.error('sampling durations must be positive')
    start = time.monotonic()
    samples = [snapshot()]
    for offset in range(args.step, args.seconds + args.step, args.step):
        time.sleep(max(0, start + min(offset, args.seconds) - time.monotonic()))
        samples.append(snapshot())
    first, last = samples[0], samples[-1]
    total = last['cpu_ticks'] - first['cpu_ticks']
    watts = [sample['discharge_w'] for sample in samples]
    average = statistics.mean(watts) if all(value is not None for value in watts) else None
    battery_full = [item['full_uwh'] for item in last['batteries'].values()]
    result = {'scenario': args.scenario, 'seconds': args.seconds,
              'cpu_busy_pct': round(100 * (1 - (last['cpu_idle_ticks'] - first['cpu_idle_ticks']) / total), 2) if total else None,
              'ram_used_mib_median': statistics.median(sample['ram_used_mib'] for sample in samples),
              'discharge_w_mean': average,
              'runtime_h_full_estimate': round(sum(battery_full)/1e6/average, 2)
              if average and battery_full and all(battery_full) else None, 'samples': samples}
    if args.startup:
        result['zsh_non_tty_interactive'] = startup(['zsh','-i','-c','exit'])
        result['kitty_version_process'] = startup(['kitty','--version'])
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
