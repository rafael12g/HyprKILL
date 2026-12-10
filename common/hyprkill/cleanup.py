"""Review and replay strictly allowlisted Fedora DNF5 transactions."""

import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from hyprixe_i18n import _
from metrics import process_memory

CANDIDATES = {
    'gnome-software': (('gnome-software', 'gnome-software-fedora-langpacks'),
                       ('gnome-software',), _('Removes the GNOME graphical software manager.')),
    'plasma-discover': (('plasma-discover', 'plasma-discover-flatpak', 'plasma-discover-packagekit',
                         'plasma-discover-notifier'), ('plasma-discover', 'DiscoverNotifier'),
                        _('Removes the KDE graphical software manager.')),
    'kf6-baloo-file': (('kf6-baloo-file',), ('baloo_file', 'baloo_file_extr'),
                      _('Removes KDE file indexing. Indexed search stops working.')),
}


def rpm_inventory():
    rows = subprocess.check_output(['rpm', '-qa', '--qf', '%{NAME}|%{NEVRA}|%{SIZE}\n'], text=True)
    records = (line.split('|') for line in rows.splitlines())
    return {nevra: {'name': name, 'installed_bytes': int(size)} for name, nevra, size in records}


def validate_transaction(document, candidates, inventory=None):
    if set(document) != {'version', 'rpms'} or document['version'] != '1.0' or not document['rpms']:
        raise ValueError(_('Unexpected DNF transaction.'))
    allowed = {name for item in candidates for name in CANDIDATES[item][0]}
    packages = []
    for operation in document['rpms']:
        nevra = operation.get('nevra', '')
        if inventory is not None:
            match = inventory.get(nevra, {}).get('name')
        else:
            match = nevra.rsplit('-', 2)[0]
        if (operation.get('action') != 'Remove' or match not in allowed
                or not re.fullmatch(r'[A-Za-z0-9._+~^:-]+', nevra)):
            raise ValueError(_('Unexpected DNF transaction.') + ' ' + nevra)
        packages.append(nevra)
    if len(set(packages)) != len(packages):
        raise ValueError(_('Unexpected DNF transaction.'))
    return packages


def system_units(user):
    try:
        log = subprocess.check_output(['systemctl', *(['--user'] if user else []),
                                       'list-units', '--type=service', '--state=running', '--plain',
                                       '--no-legend', '--no-pager'], text=True,
                                      stderr=subprocess.DEVNULL, timeout=10)
        return [line.split()[0] for line in log.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        return None


def audit(inventory):
    processes = process_memory(Path('/proc'))
    return {
        'system_services': system_units(False), 'user_services': system_units(True),
        'sampled_pids': processes['sampled_pids'], 'visible_pids': processes['visible_pids'],
        'candidates': {key: {'installed': [name for name, row in inventory.items() if row['name'] in names],
                             'visible_processes': [row for row in processes['processes']
                                                   if row['name'] in {name[:15] for name in commands}], 'effect': reason}
                       for key, (names, commands, reason) in CANDIDATES.items()},
    }


def confirmed(message):
    if not os.isatty(0) or input(message + ' [yes]: ').strip() != 'yes':
        raise ValueError(_('Operation cancelled.'))


def register(parser):
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('audit')
    for action in ('plan', 'apply'):
        actions.add_parser(action).add_argument('packages', nargs='+', choices=CANDIDATES)
    actions.add_parser('restore').add_argument('transaction', type=int)


def run(args):
    release = Path('/etc/os-release').read_text().splitlines()
    if 'ID=fedora' not in release or Path('/run/ostree-booted').exists():
        raise ValueError(_('Invalid arguments'))
    inventory = rpm_inventory()
    if args.action == 'audit':
        print(json.dumps(audit(inventory), indent=2))
        return
    if args.action in ('apply', 'restore') and os.geteuid() == 0:
        raise ValueError(_('Run this command as your desktop user.'))
    with TemporaryDirectory(prefix='hyprkill-dnf-') as temporary:
        path = Path(temporary) / 'transaction'
        env = dict(os.environ, LC_ALL='C')
        if args.action == 'restore':
            if args.transaction < 1:
                raise ValueError(_('Invalid arguments'))
            subprocess.run(['sudo', 'dnf5', 'history', 'store', str(args.transaction),
                            f'--output={path}'], check=True, env=env)
            document = json.loads((path / 'transaction.json').read_text())
            packages = validate_transaction(document, CANDIDATES)
            print(json.dumps({'transaction': args.transaction, 'restore': packages}, indent=2), flush=True)
            confirmed(_('Restore the packages from this transaction?'))
            subprocess.run(['sudo', 'dnf5', 'history', 'undo', str(args.transaction)], check=True)
            return
        names = sorted(set(args.packages))
        audit_data = audit(inventory)
        subprocess.run(['dnf5', '--cacheonly', '-y', f'--setopt=logdir={temporary}',
                        'remove', '--no-autoremove', f'--store={path}', *names],
                       check=True, env=env, stdin=subprocess.DEVNULL)
        document = json.loads((path / 'transaction.json').read_text())
        packages = validate_transaction(document, names, inventory)
        plan = {'remove': packages, 'installed_bytes': sum(inventory[row]['installed_bytes'] for row in packages),
                'candidates': {name: audit_data['candidates'][name] for name in names}}
        print(json.dumps(plan, indent=2), flush=True)
        if args.action == 'apply':
            if (audit_data['system_services'] is None or audit_data['user_services'] is None
                    or any(item['visible_processes'] for item in plan['candidates'].values())):
                raise ValueError(_('Verify service visibility and close the selected applications first.'))
            confirmed(_('Remove the packages in this exact DNF transaction?'))
            subprocess.run(['sudo', 'dnf5', 'replay', str(path)], check=True)
