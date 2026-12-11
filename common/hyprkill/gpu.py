"""Inspect DRM topology and stage an optional UWSM GPU selection."""

import json
import os
from pathlib import Path
import re
import shlex
import stat

from hyprixe_i18n import _
from metrics import number, read
from power import locked
from engine import atomic

PCI = re.compile(r'[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]')
CARD = re.compile(r'card\d+')
RENDER = re.compile(r'renderD\d+')
PANEL = re.compile(r'(eDP|LVDS|DSI)-\d+')
BEGIN = '# BEGIN HyprKILL GPU selection\n'
END = '# END HyprKILL GPU selection\n'


def topology(drm=Path('/sys/class/drm')):
    devices = []
    for node in sorted(drm.glob('card*')):
        if not CARD.fullmatch(node.name):
            continue
        device = (node / 'device').resolve()
        pci = device.name if PCI.fullmatch(device.name) else None
        driver = device / 'driver'
        connectors = [{'name': item.name.removeprefix(node.name + '-'),
                       'status': read(item / 'status'), 'enabled': read(item / 'enabled')}
                      for item in sorted(drm.glob(node.name + '-*'))]
        render = [entry.name for entry in sorted(drm.glob('renderD*'))
                  if RENDER.fullmatch(entry.name) and (entry / 'device').resolve() == device]
        vendor = read(device / 'vendor')
        kernel_driver = driver.resolve().name if driver.is_symlink() else None
        integrated = bool(pci and pci.endswith(':00:02.0') and vendor == '0x8086'
                          and kernel_driver in ('i915', 'xe'))
        companions = []
        if pci:
            for function in sorted(device.parent.glob(pci.rsplit('.', 1)[0] + '.*')):
                if function == device or not PCI.fullmatch(function.name):
                    continue
                companions.append({'pci': function.name, 'class': read(function / 'class'),
                                   'runtime_control': read(function / 'power/control'),
                                   'runtime_status': read(function / 'power/runtime_status'),
                                   'power_state': read(function / 'power_state')})
        devices.append({'card': node.name, 'render': render, 'pci': pci,
                        'driver': kernel_driver, 'known_integrated': integrated,
                        'vendor': vendor, 'boot_vga': number(device / 'boot_vga'),
                        'connectors': connectors, 'pci_functions': companions,
                        'power_state': read(device / 'power_state'), 'runtime_control': read(device / 'power/control'),
                        'runtime_status': read(device / 'power/runtime_status'),
                        'active_ms': number(device / 'power/runtime_active_time'),
                        'suspended_ms': number(device / 'power/runtime_suspended_time')})
    return devices


def panel_gpu(devices, *, require_enabled=True):
    owners = [item for item in devices if any(
        PANEL.fullmatch(conn['name']) and conn['status'] == 'connected'
        and (not require_enabled or conn['enabled'] == 'enabled')
        for conn in item['connectors'])]
    if len(owners) != 1 or not owners[0]['pci'] or not owners[0]['driver']:
        return None
    owner = owners[0]
    if any(item is not owner and (
            not item['connectors'] or any(conn['status'] != 'disconnected' or conn['enabled'] != 'disabled'
                                         for conn in item['connectors'])) for item in devices):
        return None
    return owner


def clients(devices, proc=Path('/proc'), dev=Path('/dev/dri')):
    nodes = {}
    for gpu in devices:
        for name in [gpu['card'], *gpu['render']]:
            try:
                entry = (dev / name).stat()
            except OSError:
                continue
            if stat.S_ISCHR(entry.st_mode):
                nodes[entry.st_rdev] = gpu['pci'] or gpu['card']
    result = []
    visible = inspected = 0
    for process in proc.iterdir():
        if not process.name.isdecimal():
            continue
        visible += 1
        gpus = {}
        try:
            descriptors = list((process / 'fd').iterdir())
        except OSError:
            continue
        inspected += 1
        for fd in descriptors:
            try:
                entry = fd.stat()
            except OSError:
                continue
            gpu = nodes.get(entry.st_rdev) if stat.S_ISCHR(entry.st_mode) else None
            if not gpu:
                continue
            values = {}
            for line in (read(process / 'fdinfo' / fd.name) or '').splitlines():
                key, _, value = line.partition(':')
                if key in ('drm-client-id', 'drm-driver', 'drm-pdev') or key.startswith(
                        ('drm-engine-', 'drm-cycles-', 'drm-resident-', 'drm-total-', 'drm-shared-')):
                    values[key] = value.strip()
            gpus.setdefault(gpu, []).append(values)
        if gpus:
            result.append({'pid': int(process.name), 'name': read(process / 'comm'), 'devices': gpus})
    return {'visible_pids': visible, 'inspected_pids': inspected, 'clients': result}


def report(audit=False):
    devices = topology()
    owner = panel_gpu(devices)
    result = {'devices': devices, 'eco_candidate': owner['pci'] if owner and owner['known_integrated'] else None,
              'AQ_DRM_DEVICES': os.environ.get('AQ_DRM_DEVICES')}
    if audit:
        result.update(clients(devices))
    return result


def selection(devices, pci, runtime):
    owner = panel_gpu(devices, require_enabled=False)
    if not owner or not owner['known_integrated'] or owner['pci'] != pci or not runtime.is_absolute() or ':' in str(runtime):
        return None
    card = Path('/dev/dri') / owner['card']
    if not card.is_char_device():
        return None
    node = runtime / ('hyprkill-drm-' + pci.replace(':', '-'))
    temporary = node.with_name(node.name + f'-{os.getpid()}')
    temporary.symlink_to(card)
    try:
        temporary.replace(node)
    finally:
        temporary.unlink(missing_ok=True)
    return node


def configure(action, apply, config, devices):
    owner = panel_gpu(devices)
    if action == 'eco' and (not owner or not owner['known_integrated'] or len(devices) < 2):
        raise ValueError(_('GPU wiring does not support a safe integrated-only selection.'))
    path = config / 'uwsm/env-hyprland'
    plan = {'action': action, 'file': str(path), 'next_session': True,
            'selected_pci': owner['pci'] if action == 'eco' else None}
    if not apply:
        plan['existing_override'] = 'AQ_DRM_DEVICES' in (read(path) or '').partition(BEGIN)[0]
        return plan
    with locked():
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(str(path))
        original = path.read_text() if path.exists() else ''
        if BEGIN in original or END in original:
            if original.count(BEGIN) != 1 or original.count(END) != 1 or not original.endswith(END):
                raise ValueError(str(path))
            text, _, block = original.partition(BEGIN)
            if not block.startswith('if _hyprkill_gpu='):
                raise ValueError(str(path))
            original = text.removesuffix('\n')
        elif action != 'eco':
            return plan
        if action == 'eco':
            if 'AQ_DRM_DEVICES' in original:
                raise ValueError(_('UWSM already configures AQ_DRM_DEVICES.'))
            binary = shlex.quote(str(Path.home() / '.local/bin/hyprkill'))
            block = (f'if _hyprkill_gpu=$({binary} gpu resolve {owner["pci"]}); then\n'
                     '    export AQ_DRM_DEVICES="$_hyprkill_gpu"\nfi\nunset _hyprkill_gpu\n')
            original += '\n' + BEGIN + block + END
        if path.exists() or original:
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            atomic(path, original)
    return plan


def register(parser):
    actions = parser.add_subparsers(dest='action', required=True)
    for name in ('status', 'audit'):
        actions.add_parser(name)
    for name in ('eco', 'hybrid', 'performance', 'restore'):
        actions.add_parser(name).add_argument('--apply', action='store_true')
    actions.add_parser('resolve').add_argument('pci')
    prime = actions.add_parser('offload')
    prime.add_argument('pci')
    import argparse
    prime.add_argument('argv', nargs=argparse.REMAINDER)


def run(args):
    if args.action in ('status', 'audit'):
        result = report(args.action == 'audit')
    elif args.action == 'resolve':
        runtime = os.environ.get('XDG_RUNTIME_DIR')
        if not runtime or not (node := selection(topology(), args.pci, Path(runtime))):
            return 1
        print(node)
        return
    elif args.action == 'offload':
        gpu = next((item for item in topology() if item['pci'] == args.pci), None)
        argv = args.argv[1:] if args.argv[:1] == ['--'] else args.argv
        if not gpu or not argv or gpu['driver'] not in ('i915', 'xe', 'amdgpu', 'nouveau'):
            raise ValueError(_('Invalid arguments'))
        prime = 'pci-' + args.pci.replace(':', '_').replace('.', '_')
        os.execvpe(argv[0], argv, dict(os.environ, DRI_PRIME=prime))
    else:
        config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
        result = configure(args.action, args.apply, config, topology())
    print(json.dumps(result, indent=2))
