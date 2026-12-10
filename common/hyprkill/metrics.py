"""Read Linux counters without changing device or service state."""

from pathlib import Path

from telemetry import discharge


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return None


def number(path):
    try:
        return int(read(path))
    except (TypeError, ValueError):
        return None


def fields(text):
    return {key: int(value.split()[0]) for line in text.splitlines()
            for key, _, value in [line.partition(':')] if value.split() and value.split()[0].isdigit()}


def process_memory(proc):
    rows = []
    observed = 0
    for pid in proc.iterdir():
        if not pid.name.isdecimal():
            continue
        observed += 1
        rollup = read(pid / 'smaps_rollup')
        if not rollup:
            continue
        memory = fields(rollup)
        if 'Pss' not in memory:
            continue
        rows.append({'pid': int(pid.name), 'name': read(pid / 'comm'),
                     'pss_kib': memory['Pss'], 'swap_pss_kib': memory.get('SwapPss'),
                     'cgroup': read(pid / 'cgroup')})
    cgroups = {}
    for row in rows:
        group = row['cgroup']
        if group:
            cgroups[group] = cgroups.get(group, 0) + row['pss_kib']
    return {'visible_pids': observed, 'sampled_pids': len(rows), 'cgroup_pss_kib': cgroups,
            'processes': sorted(rows, key=lambda row: row['pss_kib'], reverse=True)}


def cpu_details(sysfs=Path('/sys')):
    """Record cpuidle counters and sampled policy frequencies at series boundaries."""
    root = sysfs / 'devices/system/cpu'
    states = {}
    for entry in root.glob('cpu[0-9]*/cpuidle/state*'):
        name = read(entry / 'name')
        residency = number(entry / 'time')
        count = number(entry / 'usage')
        if name is None or residency is None or count is None:
            continue
        item = states.setdefault(name, {'time_us': 0, 'entries': 0})
        item['time_us'] += residency
        item['entries'] += count
    policies = {item.name: {'governor': read(item / 'scaling_governor'),
                            'frequency_khz': number(item / 'scaling_cur_freq'),
                            'energy_preference': read(item / 'energy_performance_preference')}
                for item in sorted((root / 'cpufreq').glob('policy*'))}
    return {'idle_states': states, 'frequency_policies': policies}


def snapshot(proc=Path('/proc'), sysfs=Path('/sys'), *, pss=False):
    memory = fields((proc / 'meminfo').read_text())
    stat = (proc / 'stat').read_text().splitlines()
    ticks = list(map(int, stat[0].split()[1:9]))
    supplies = sysfs / 'class/power_supply'
    batteries = {dev.name: {
        'status': read(dev / 'status'), 'remaining_uwh': number(dev / 'energy_now'),
        'full_uwh': number(dev / 'energy_full'),
    } for dev in sorted(supplies.glob('*')) if read(dev / 'type') == 'Battery'}
    zram = {}
    for dev in sorted((sysfs / 'block').glob('zram[0-9]*')):
        values = (read(dev / 'mm_stat') or '').split()
        if len(values) >= 3 and all(value.isdecimal() for value in values[:3]):
            zram[dev.name] = dict(zip(('original_bytes', 'compressed_bytes', 'allocated_bytes'),
                                      map(int, values[:3])))
    temperatures = [number(chip / 'temp1_input')
                    for chip in sorted((sysfs / 'class/hwmon').glob('hwmon*'))
                    if read(chip / 'name') in ('coretemp', 'k10temp')]
    result = {
        'ram_used_kib': memory['MemTotal'] - memory['MemAvailable'],
        'ram_available_kib': memory['MemAvailable'],
        'swap_used_kib': memory['SwapTotal'] - memory['SwapFree'],
        'swap_total_kib': memory['SwapTotal'],
        'zram': zram,
        'pressure': {name: read(proc / 'pressure' / name) for name in ('cpu', 'memory', 'io')},
        'cpu_ticks': sum(ticks), 'cpu_idle_ticks': ticks[3] + ticks[4],
        'cpu_counters': {line.split()[0]: int(line.split()[1]) for line in stat
                         if line.startswith(('ctxt ', 'intr ', 'softirq ', 'procs_running '))},
        'cpu_temperature_c': next((temp / 1000 for temp in temperatures if temp is not None), None),
        'batteries': batteries, 'instantaneous_discharge_w': discharge(supplies),
        'backlight': {device.name: {'actual': number(device / 'actual_brightness'),
                                   'max': number(device / 'max_brightness')}
                      for device in sorted((sysfs / 'class/backlight').glob('*'))},
    }
    if pss:
        result.update(process_memory(proc))
    return result


def cpu_busy(first, last):
    total = last['cpu_ticks'] - first['cpu_ticks']
    idle = last['cpu_idle_ticks'] - first['cpu_idle_ticks']
    return round(100 * (total - idle) / total, 2) if 0 <= idle <= total and total else None
