"""Read instantaneous kernel telemetry without waking the discrete GPU."""

import json
from pathlib import Path
import sys


def discharge(root=Path('/sys/class/power_supply')):
    batteries = []
    for path in sorted(root.glob('*')):
        try:
            if (path / 'type').read_text().strip() != 'Battery':
                continue
            if (path / 'status').read_text().strip() != 'Discharging':
                continue
            if (path / 'power_now').exists():
                amount = abs(int((path / 'power_now').read_text())) / 1e6
            else:
                current = int((path / 'current_now').read_text())
                voltage = int((path / 'voltage_now').read_text())
                amount = abs(current * voltage) / 1e12
            batteries.append(amount)
        except (OSError, ValueError):
            return None
    return sum(batteries) if batteries else None


def main():
    watts = discharge()
    print(json.dumps({'text': '' if watts is None else f'{watts:.1f} W',
                      'class': 'unavailable' if watts is None else 'discharging'}))


if __name__ == '__main__':
    main()
