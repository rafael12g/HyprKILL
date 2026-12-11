"""Attribute sampled Linux memory to Codex and summarize a local config file."""

from collections import defaultdict, deque
import os
from pathlib import Path
import stat
import tomllib


CODEX_NAMES = frozenset({
    'codex', 'codex-cli', 'codex-linux-x64', 'codex-linux-arm64',
    'codex-x86_64-unknown-linux-musl', 'codex-aarch64-unknown-linux-musl',
    'codex-x86_64-unknown-linux-gnu', 'codex-aarch64-unknown-linux-gnu',
})
BROWSER_NAMES = frozenset({
    'brave', 'brave-browser', 'chrome', 'chrome_crashpad_handler',
    'chromium', 'chromium-browser', 'firefox', 'google-chrome', 'headless_shell',
})
MEMORY_FIELDS = ('pss_kib', 'rss_kib', 'uss_kib')


def _process_names(row):
    return {
        row[key].rsplit('/', 1)[-1].removesuffix(' (deleted)')
        for key in ('name', 'exe') if row.get(key)
    }


def _process_role(names):
    if names & CODEX_NAMES:
        return 'codex'
    if names & BROWSER_NAMES:
        return 'browser'
    if any(name.startswith('mcp-') or name.endswith(('-mcp', '-mcp-server')) for name in names):
        return 'mcp'
    return None


def _memory_totals(rows):
    totals = {}
    sampled = {}
    for metric in MEMORY_FIELDS:
        values = [row[metric] for row in rows if row[metric] is not None]
        totals[metric] = sum(values) if values else None
        sampled[metric] = len(values)
    return totals, sampled


def attribute_processes(rows, root_pids=()):
    """Find Codex trees through PID/PPID links and count each process once."""
    by_pid = {row['pid']: row for row in rows}
    roles_by_pid = {pid: _process_role(_process_names(row)) for pid, row in by_pid.items()}
    requested = set(root_pids)
    anchors = (requested & by_pid.keys()) | {
        pid for pid, role in roles_by_pid.items() if role == 'codex'
    }
    children = defaultdict(list)
    for pid, row in by_pid.items():
        children[row.get('ppid')].append(pid)

    included = set(anchors)
    queue = deque(anchors)
    while queue:
        for pid in children[queue.popleft()]:
            if pid not in included:
                included.add(pid)
                queue.append(pid)

    roots = sorted(pid for pid in included if by_pid[pid].get('ppid') not in included)
    processes = {}
    for root in (*roots, *sorted(anchors)):
        if root in processes:
            continue
        queue = deque([(root, 'descendant')])
        while queue:
            pid, inherited_role = queue.popleft()
            if pid in processes:
                continue
            row = by_pid[pid]
            role = roles_by_pid[pid] or inherited_role
            processes[pid] = {
                'pid': pid, 'ppid': row.get('ppid'), 'root_pid': root, 'role': role,
                **{metric: row.get(metric) for metric in MEMORY_FIELDS},
            }
            child_role = role if role in ('mcp', 'browser') else 'descendant'
            queue.extend((child, child_role) for child in children[pid])

    processes = sorted(processes.values(), key=lambda row: row['pid'])
    role_rows = defaultdict(list)
    for row in processes:
        role_rows[row['role']].append(row)
    roles = {}
    for role, members in sorted(role_rows.items()):
        totals, sampled = _memory_totals(members)
        roles[role] = {'process_count': len(members), 'totals': totals, 'sampled': sampled}
    totals, sampled = _memory_totals(processes)
    return {
        'process_count': len(processes),
        'root_pids': sorted({row['root_pid'] for row in processes}),
        'missing_root_pids': sorted(requested - by_pid.keys()),
        'totals': totals,
        'sampled': sampled,
        'roles': roles,
        'processes': processes,
    }


def _owned_regular_file(details):
    return stat.S_ISREG(details.st_mode) and details.st_uid == os.getuid()


def _table(value):
    return value if isinstance(value, dict) else {}


def _entry_counts(entries, *, skip_default=False):
    enabled = disabled = unspecified = 0
    for key, entry in _table(entries).items():
        if (skip_default and key == '_default') or not isinstance(entry, dict):
            continue
        flag = entry.get('enabled')
        if flag is True:
            enabled += 1
        elif flag is False:
            disabled += 1
        else:
            unspecified += 1
    return {
        'total': enabled + disabled + unspecified,
        'explicitly_enabled': enabled,
        'explicitly_disabled': disabled,
        'unspecified': unspecified,
    }


def _positive_integer(value):
    return value if type(value) is int and value > 0 else None


def audit_config(path=None):
    """Read one ordinary user-owned TOML file and return allowlisted metadata."""
    try:
        if path is None:
            codex_home = os.environ.get('CODEX_HOME')
            path = (Path(codex_home) if codex_home else Path.home() / '.codex') / 'config.toml'
        path = Path(path).expanduser()
        if not _owned_regular_file(path.lstat()):
            return {'status': 'unsupported_file'}
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, 'rb') as stream:
            if not _owned_regular_file(os.fstat(stream.fileno())):
                return {'status': 'unsupported_file'}
            data = tomllib.load(stream)
    except FileNotFoundError:
        return {'status': 'missing'}
    except (ValueError, RecursionError):
        return {'status': 'invalid'}
    except (OSError, RuntimeError):
        return {'status': 'unreadable'}

    agents = _table(data.get('agents'))
    enabled = agents.get('enabled')
    return {
        'status': 'ok',
        'agents': {
            'enabled': enabled if isinstance(enabled, bool) else None,
            'max_concurrent_threads_per_session': _positive_integer(
                agents.get('max_concurrent_threads_per_session')),
            'max_threads': _positive_integer(agents.get('max_threads')),
            'custom_roles': sum(isinstance(value, dict) for value in agents.values()),
        },
        'mcp_servers': _entry_counts(data.get('mcp_servers')),
        'plugins': _entry_counts(data.get('plugins'), skip_default=True),
        'apps': _entry_counts(data.get('apps'), skip_default=True),
    }
