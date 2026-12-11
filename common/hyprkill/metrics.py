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
        status = fields(read(pid / 'status') or '')
        rollup = fields(read(pid / 'smaps_rollup') or '')
        faults = process_stat(pid)
        try:
            executable = Path((pid / 'exe').readlink()).name
        except OSError:
            executable = None
        private = ('Private_Clean', 'Private_Dirty', 'Private_Hugetlb')
        rows.append({
            'pid': int(pid.name), 'ppid': status.get('PPid'), 'name': read(pid / 'comm'),
            'exe': executable, 'pss_kib': rollup.get('Pss'),
            'rss_kib': rollup.get('Rss', status.get('VmRSS')),
            'uss_kib': sum(rollup.get(name, 0) for name in private) if 'Pss' in rollup else None,
            'swap_pss_kib': rollup.get('SwapPss'), 'major_faults': faults.get('major_faults'),
            'cgroup': read(pid / 'cgroup'),
        })
    cgroups = {}
    for row in rows:
        group = row['cgroup']
        if group and row['pss_kib'] is not None:
            cgroups[group] = cgroups.get(group, 0) + row['pss_kib']
    sampled = [row for row in rows if row['pss_kib'] is not None]
    return {'visible_pids': observed, 'sampled_pids': len(sampled), 'cgroup_pss_kib': cgroups,
            'processes': sorted(sampled, key=lambda row: row['pss_kib'], reverse=True),
            'unreadable_processes': [row for row in rows if row['pss_kib'] is None]}


def process_stat(node):
    # The comm field can contain spaces and parentheses.
    stat = (read(node / 'stat') or '').rpartition(') ')[2].split()
    if len(stat) < 20:
        return {}
    try:
        return {'state': stat[0], 'major_faults': int(stat[9]), 'start_ticks': int(stat[19])}
    except ValueError:
        return {}


def memory_audit(proc=Path('/proc'), sysfs=Path('/sys')):
    report = snapshot(proc, sysfs, pss=True)
    meminfo = fields((proc / 'meminfo').read_text())
    report['meminfo_kib'] = {key: meminfo[key] for key in (
        'MemTotal', 'MemAvailable', 'AnonPages', 'Mapped', 'Shmem', 'Unevictable', 'Slab',
        'SReclaimable', 'SUnreclaim', 'KernelStack', 'PageTables', 'Percpu', 'Cached',
        'Buffers', 'AnonHugePages', 'ShmemHugePages', 'VmallocUsed',
    ) if key in meminfo}
    report['kernel_settings'] = {
        'mglru': read(sysfs / 'kernel/mm/lru_gen/enabled'),
        'swappiness': number(proc / 'sys/vm/swappiness'),
        'transparent_hugepage': read(sysfs / 'kernel/mm/transparent_hugepage/enabled'),
        'zram_algorithms': {node.name: read(node / 'comp_algorithm')
                            for node in sorted((sysfs / 'block').glob('zram[0-9]*'))},
    }
    slabinfo = read(proc / 'slabinfo')
    report['slabinfo_accessible'] = slabinfo is not None
    if slabinfo:
        caches = []
        for line in slabinfo.splitlines():
            columns = line.split()
            if len(columns) > 4 and all(item.isdecimal() for item in columns[1:4]):
                name, active, allocated, size = columns[:4]
                caches.append({'name': name, 'active_object_bytes': int(active) * int(size),
                               'allocated_object_bytes': int(allocated) * int(size)})
        report['slab_caches'] = sorted(caches, key=lambda row: row['allocated_object_bytes'], reverse=True)[:30]
    families = {}
    for row in report['processes'] + report['unreadable_processes']:
        name = (row['exe'] if row['exe'] in ('brave', 'codex', 'kitty')
                else row['name'] or row['exe'] or '?')
        total = families.setdefault(name, {'pss_kib': 0, 'swap_pss_kib': 0, 'pids': 0, 'sampled_pids': 0})
        total['pids'] += 1
        if row['pss_kib'] is not None:
            total['sampled_pids'] += 1
            total['pss_kib'] += row['pss_kib']
        total['swap_pss_kib'] += row['swap_pss_kib'] or 0
    report['families'] = dict(sorted(families.items(), key=lambda item: -item[1]['pss_kib']))
    report['observed_pss_kib'] = sum(total['pss_kib'] for total in families.values())
    report['used_minus_observed_pss_kib'] = report['ram_used_kib'] - report['observed_pss_kib']
    report['cgroup_memory_bytes'] = {
        group: number(sysfs / 'fs/cgroup' / group[3:].strip('/') / 'memory.current')
        for group in report['cgroup_pss_kib'] if group.startswith('0::/')
    }
    return report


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
    fault_count = next((int(line.split()[1]) for line in (read(proc / 'vmstat') or '').splitlines()
                        if line.startswith('pgmajfault ')), None)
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
        'major_faults_total': fault_count,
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
