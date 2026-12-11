"""Native GTK control centre for the existing Hyprland session."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
import shutil
from pathlib import Path
import time
import subprocess
import sys

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

from theme import ROOT, Theme
from cli import VERSION
from design import Design
import power
from hyprixe_i18n import _


class Control(Gtk.ApplicationWindow):
    def __init__(self, application, quick=False):
        super().__init__(application=application, title=_('Quick controls') if quick else 'HyprKILL')
        self.quick = quick
        self.set_default_size(448 if quick else 948, 584 if quick else 624)
        self.get_style_context().add_class('hyprkill')
        self.provider = Gtk.CssProvider()
        self.reload_css()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.connect('destroy', self.close)
        self.manager = Theme()
        self.prefs = power.read_settings()
        self.panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(self.panel)
        masthead = Gtk.Box(spacing=12, border_width=12)
        masthead.get_style_context().add_class('masthead')
        icon_path = ROOT / 'design/icons/org.hyprkill.Control.svg'
        icon = Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon_path), 24, 24, True))
        masthead.pack_start(icon, False, False, 0)
        brand = Gtk.Label(label='HyprKILL', xalign=0)
        brand.get_style_context().add_class('brand')
        masthead.pack_start(brand, False, False, 0)
        edition = Gtk.Label(label='Inferno Premium', xalign=0)
        edition.get_style_context().add_class('dim-label')
        masthead.pack_start(edition, True, True, 0)
        version = Gtk.Label(label=VERSION)
        version.get_style_context().add_class('diagnostic')
        masthead.pack_end(version, False, False, 0)
        self.panel.pack_start(masthead, False, False, 0)
        body = Gtk.Box()
        self.panel.pack_start(body, True, True, 0)
        self.pages = Gtk.Stack(transition_type=Gtk.StackTransitionType.NONE, vhomogeneous=False)
        if not quick:
            sidebar = Gtk.StackSidebar(stack=self.pages)
            sidebar.get_style_context().add_class('navigation')
            sidebar.set_size_request(164, -1)
            body.pack_start(sidebar, False, False, 0)
        body.pack_start(self.pages, True, True, 0)
        self.status = Gtk.Label(xalign=0, wrap=True, selectable=True, margin=12, max_width_chars=68)
        self.feedback = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, max_content_height=144,
                                           propagate_natural_height=True, no_show_all=True)
        self.feedback.add(self.status)
        self.panel.pack_end(self.feedback, False, False, 0)
        if quick:
            self.quick_controls()
        else:
            self.overview()
            self.appearance()
            self.displays()
            self.link_page('audio', _('Audio'), (_('Audio'), 'hyprixe-audio'))
            self.link_page('network', _('Network'), (_('Network menu'), 'hyprixe-network'))
            self.link_page('bluetooth', _('Bluetooth'), (_('Bluetooth'), 'hyprixe-bluetooth'))
            self.energy()
            self.performance()
            self.applications()
            self.keybindings()
            self.maintenance()

    def close(self, _window):
        self.pool.shutdown(wait=False, cancel_futures=True)
        Gtk.StyleContext.remove_provider_for_screen(Gdk.Screen.get_default(), self.provider)

    def reload_css(self):
        manager = Theme()
        palette_path = manager.current / 'palette.json'
        palette = json.loads(palette_path.read_text()) if manager.read() else None
        css = manager.design.render(ROOT / 'design/gtk.css', palette)
        self.provider.load_from_data(css.encode())

    def page(self, name, title):
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        space = 16 if self.quick else 24
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=space, margin=space)
        caption = Gtk.Label(label=title, xalign=0, wrap=True)
        caption.get_style_context().add_class('page-title')
        content.pack_start(caption, False, False, 0)
        grid = Gtk.Grid(row_spacing=8 if self.quick else 12, column_spacing=16)
        content.pack_start(grid, False, False, 0)
        scroll.add(content)
        self.pages.add_titled(scroll, name, title)
        return grid

    def link_page(self, name, title, action):
        grid = self.page(name, title)
        label, command = action
        self.button(grid, 0, label, lambda: self.open_tool(command))
        return grid

    def open_tool(self, *args):
        self.work(lambda: subprocess.Popen(args, start_new_session=True) and '')

    def button(self, grid, row, name, callback):
        button = Gtk.Button(label=name, halign=Gtk.Align.START)
        button.connect('clicked', lambda _button: callback())
        grid.attach(button, 1, row, 1, 1)
        return button

    def field(self, grid, row, name, widget):
        label = Gtk.Label(label=name, xalign=0, wrap=True, max_width_chars=27)
        label.set_mnemonic_widget(widget)
        grid.attach(label, 0, row, 1, 1)
        grid.attach(widget, 1, row, 1, 1)

    def invoke(self, *args):
        executable = Path.home() / '.local/bin/hyprkill'
        self.work(lambda: subprocess.run([str(executable), *args], capture_output=True,
                                         text=True, timeout=100, check=True).stdout.strip())

    def work(self, callback):
        self.pages.set_sensitive(False)
        self.status.set_text('')
        self.feedback.hide()
        future = self.pool.submit(callback)
        future.add_done_callback(lambda result: GLib.idle_add(self.finish, result))

    def finish(self, result):
        if not self.get_realized():
            return False
        try:
            value = result.result()
            self.status.set_text(value if isinstance(value, str) else _('Applied'))
            self.reload_css()
            settings = self.manager.load_state() or {}
            image = settings.get('wallpaper')
            if not self.quick and image and Path(image).is_file():
                self.wallpaper.set_filename(image)
                self.update_preview(image)
        except subprocess.CalledProcessError as error:
            self.status.set_text((error.stderr or error.stdout or str(error)).strip())
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.status.set_text(str(error))
        self.feedback.set_visible(bool(self.status.get_text()))
        self.pages.set_sensitive(True)
        return False

    def appearance(self):
        grid = self.page('appearance', _('Appearance'))
        state = self.manager.load_state() or {}
        combo = Gtk.ComboBoxText()
        for theme in self.manager.design.themes:
            combo.append(theme, theme.replace('-', ' ').title())
        combo.set_active_id(state.get('variant', 'inferno'))
        self.field(grid, 0, _('Theme'), combo)
        combo.connect('changed', lambda box: self.invoke('theme', 'apply', box.get_active_id()))
        wallpaper = Gtk.FileChooserButton.new(_('Choose a wallpaper'), Gtk.FileChooserAction.OPEN)
        filtered = Gtk.FileFilter()
        filtered.add_pixbuf_formats()
        wallpaper.add_filter(filtered)
        wallpaper.set_current_folder(str(ROOT / 'wallpapers'))
        image = Gtk.Image(halign=Gtk.Align.END, valign=Gtk.Align.START)
        image.get_style_context().add_class('wallpaper-preview')
        self.preview = image
        self.wallpaper = wallpaper
        if state.get('wallpaper') and Path(state['wallpaper']).is_file():
            wallpaper.set_filename(state['wallpaper'])
            self.update_preview(state['wallpaper'])
        wallpaper.connect('file-set', lambda widget: self.invoke('theme', 'wallpaper', widget.get_filename()))
        self.field(grid, 1, _('Wallpaper'), wallpaper)
        grid.attach(image, 2, 0, 1, 6)
        accent = Gtk.ColorButton()
        color = Gdk.RGBA()
        color.parse(state.get('accent') or Design().palette(state.get('variant'))['accent'])
        accent.set_rgba(color)
        def select_color(button):
            value = button.get_rgba()
            self.invoke('theme', 'accent', '#{:02x}{:02x}{:02x}'.format(
                *(round(channel * 255) for channel in (value.red, value.green, value.blue))))
        accent.connect('color-set', select_color)
        self.field(grid, 2, _('Accent colour'), accent)
        layout = Gtk.ComboBoxText()
        for key, title in (('instrument', _('Instrument')), ('minimal', _('Minimal')),
                           ('compact', _('Compact')), ('technical', _('Technical'))):
            layout.append(key, title)
        layout.set_active_id(self.prefs.get('layout', 'instrument'))
        self.field(grid, 3, _('Waybar layout'), layout)
        effects = Gtk.ComboBoxText()
        for key, title in (('off', _('Off')), ('precise', _('Precise')), ('cinematic', _('Cinematic'))):
            effects.append(key, title)
        current_effects = self.prefs.get('effects', 'cinematic' if self.prefs['profile'] == 'performance' else 'precise')
        effects.set_active_id(current_effects if self.prefs.get('animations', True) else 'off')
        self.field(grid, 4, _('Effects'), effects)
        date = Gtk.CheckButton(label=_('Show date'), active=self.prefs.get('date', True))
        grid.attach(date, 1, 10, 1, 1)
        controls = {}
        for row, (key, name, default, step) in enumerate((
                ('bar', _('Waybar height'), self.manager.design.system['geometry']['bar'], 1), ('opacity', _('Window opacity'), 1, .01),
                ('border', _('Border width'), 1, 1), ('inner', _('Inner gaps'), 4, 1),
                ('outer', _('Outer gaps'), 8, 1)), 5):
            lower, upper = power.SETTINGS[key]
            widget = Gtk.SpinButton.new_with_range(lower, upper, step)
            widget.set_value(self.prefs.get(key, default))
            controls[key] = widget
            self.field(grid, row, name, widget)

        def apply():
            values = {key: widget.get_value() if key == 'opacity' else widget.get_value_as_int()
                      for key, widget in controls.items()}
            values.update(layout=layout.get_active_id(), effects=effects.get_active_id(),
                          animations=True, date=date.get_active())
            self.work(lambda: power.reconfigure(settings=values))

        self.button(grid, 11, _('Apply'), apply).get_style_context().add_class('suggested-action')
        self.button(grid, 12, _('Restore default theme'), lambda: self.invoke('theme', 'default'))

    def update_preview(self, path):
        try:
            self.preview.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 185, 140, True))
        except GLib.Error:
            self.preview.clear()

    def energy(self, grid=None, row=0):
        if grid is None:
            grid = self.page('power', _('Power'))
        combo = Gtk.ComboBoxText()
        for name in power.PROFILES:
            combo.append(name, name.upper())
        combo.set_active_id(self.prefs['profile'])
        self.field(grid, row, _('Power profile'), combo)
        combo.connect('changed', lambda box: self.invoke('power', 'set', box.get_active_id()))
        if not self.quick:
            automatic = Gtk.CheckButton(label=_('Automatic power profiles'), active=self.prefs.get('auto', False))
            automatic.connect('toggled', lambda widget: self.invoke('power', 'auto', 'on' if widget.get_active() else 'off'))
            grid.attach(automatic, 1, row + 1, 1, 1)

    def displays(self, grid=None, row=0):
        if grid is None:
            grid = self.page('displays', _('Displays'))
        modes = Gtk.ComboBoxText()
        try:
            monitors = json.loads(power.run('hyprctl', '-j', 'monitors'))
            monitor = next(item for item in monitors if power.OUTPUT.fullmatch(item['name']))
            for mode in monitor.get('availableModes', []):
                match = power.MODE.fullmatch(mode)
                if match and match[1] == f"{monitor['width']}x{monitor['height']}":
                    value = str(float(match[2]))
                    modes.append(value, mode)
            modes.set_active_id(str(float(self.prefs.get('refresh', round(monitor['refreshRate'], 2)))))
        except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError):
            modes.set_sensitive(False)
        self.field(grid, row, _('Balanced refresh rate'), modes)
        def select_refresh(box):
            hz = float(box.get_active_id())
            self.work(lambda: power.reconfigure(settings={'refresh': hz}))
        modes.connect('changed', select_refresh)
        if not self.quick:
            self.button(grid, row + 1, _('Display projection'), lambda: self.open_tool('hyprixe-display'))
            self.button(grid, row + 2, _('Brightness'), lambda: self.open_tool('hyprixe-brightness-popup', '--toggle'))

    def overview(self):
        from gpu import topology
        from metrics import snapshot

        grid = self.page('overview', _('Overview'))
        grid.set_column_homogeneous(True)
        cards = {}
        for index, (key, title) in enumerate((
                ('profile', _('Power profile')), ('memory', _('Memory')),
                ('watts', _('Discharge (W)')), ('temperature', _('Temperature (°C)')),
                ('battery', _('Battery')), ('gpu', _('Graphics processors')))):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, hexpand=True)
            card.get_style_context().add_class('metric-card')
            if key == 'memory':
                card.get_style_context().add_class('primary')
            label = Gtk.Label(label=title, xalign=0, wrap=True)
            label.get_style_context().add_class('metric-label')
            value = Gtk.Label(label='—', xalign=0, wrap=True, selectable=True)
            value.get_style_context().add_class('metric-value' if key != 'gpu' else 'diagnostic')
            card.pack_start(label, False, False, 0)
            card.pack_start(value, False, False, 0)
            grid.attach(card, index % 2, index // 2, 1, 1)
            cards[key] = value

        def collect():
            data = snapshot()
            batteries = data['batteries'].values()
            ratios = [bat['remaining_uwh'] / bat['full_uwh'] for bat in batteries
                      if bat.get('full_uwh') and bat['remaining_uwh'] is not None]
            return {
                'profile': power.read_settings()['profile'].upper(),
                'memory': f"{data['ram_used_kib'] / 1048576:.2f} GiB",
                'watts': data['instantaneous_discharge_w'],
                'temperature': data['cpu_temperature_c'],
                'battery': ' · '.join(f'{ratio:.0%}' for ratio in ratios) or None,
                'gpu': '\n'.join(f"{row['driver'] or '—'} · {row['pci'] or row['card']} · {row['runtime_status'] or '—'}"
                                 for row in topology()) or None,
            }

        def show(data):
            for key, label in cards.items():
                value = data[key]
                label.set_text('—' if value is None else str(value))

        self.live_page(grid, collect, show, 15)

    def quick_controls(self):
        grid = self.page('quick', _('Quick controls'))
        grid.set_column_spacing(12)
        self.energy(grid, 0)
        self.displays(grid, 1)
        self.toggle(grid, 2, _('Wi-Fi'), ('nmcli', 'radio', 'wifi'),
                    lambda value: {'enabled': True, 'disabled': False}.get(value),
                    lambda on: ('nmcli', 'radio', 'wifi', 'on' if on else 'off'))
        self.toggle(grid, 3, _('Bluetooth'), ('bluetoothctl', 'show'),
                    lambda value: next((line.endswith('yes') for line in value.splitlines()
                                        if line.strip().startswith('Powered: ')), None),
                    lambda on: ('bluetoothctl', 'power', 'on' if on else 'off'))
        self.toggle(grid, 4, _('Do Not Disturb'), ('swaync-client', '-sw', '-D'),
                    lambda value: {'true': True, 'false': False}.get(value.lower()),
                    lambda on: ('swaync-client', '-sw', '-dn' if on else '-df'))
        self.slider(grid, 5, _('Volume'), ('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@'),
                    lambda text: int(round(float(text.split()[1]) * 100)),
                    lambda value: ('wpctl', 'set-volume', '@DEFAULT_AUDIO_SINK@', f'{value}%'))
        self.slider(grid, 6, _('Brightness'), ('brightnessctl', '-m'),
                    lambda text: int(text.split(',')[3].rstrip('%')),
                    lambda value: ('brightnessctl', '-q', 'set', f'{value}%'))
        if shutil.which('hyprsunset') and power.run('pgrep', '-u', str(os.getuid()), '-x', 'hyprsunset', check=False):
            self.toggle(grid, 7, _('Night light'), ('hyprctl', 'hyprsunset', 'temperature'),
                        lambda text: int(text) < 6500 if text.isdecimal() else None,
                        lambda on: ('hyprctl', 'hyprsunset', 'temperature', '4200' if on else '6500'))
        actions = Gtk.Box(spacing=8)
        for label, args in (
                (_('Lock'), ('hyprixe-session', 'lock')),
                (_('Settings'), (str(Path.home() / '.local/bin/hyprkill'), 'control'))):
            button = Gtk.Button(label=label)
            button.connect('clicked', lambda _button, args=args: self.open_tool(*args))
            actions.pack_start(button, False, False, 0)
        grid.attach(actions, 0, 8, 2, 1)

    def toggle(self, grid, row, label, query, parse, change):
        button = Gtk.Button(label='—')
        state = None

        def update(value):
            nonlocal state
            state = value
            button.set_sensitive(value is not None)
            button.set_label('—' if value is None else _('On') if value else _('Off'))

        def collect():
            return parse(self.probe(*query))

        def change_state(_button):
            button.set_sensitive(False)
            def apply():
                power.run(*change(not state))
                return collect()
            self.schedule(apply, update, lambda: update(state))

        update(None)
        self.field(grid, row, label, button)
        button.connect('clicked', change_state)
        self.schedule(collect, update)

    def slider(self, grid, row, label, query, parse, change):
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1 if query[0] == 'brightnessctl' else 0, 100, 1)
        scale.set_hexpand(True)
        scale.set_digits(0)
        scale.set_sensitive(False)
        scale.connect('format-value', lambda _scale, value: f'{value:.0f}%')
        self.field(grid, row, label, scale)
        timeout = 0

        def changed(widget):
            nonlocal timeout
            if timeout:
                GLib.source_remove(timeout)
            def commit():
                nonlocal timeout
                timeout = 0
                self.schedule(lambda: power.run(*change(int(widget.get_value()))))
                return False
            timeout = GLib.timeout_add(180, commit)

        def initialize(value):
            scale.set_value(value)
            scale.set_sensitive(True)
            scale.connect('value-changed', changed)

        def dispose(_widget):
            if timeout:
                GLib.source_remove(timeout)

        scale.connect('destroy', dispose)
        def collect():
            return parse(self.probe(*query))
        self.schedule(collect, initialize)

    @staticmethod
    def probe(*args):
        return subprocess.check_output(args, timeout=3, text=True, stderr=subprocess.DEVNULL,
                                       env=dict(os.environ, LC_ALL='C')).strip()

    def schedule(self, collect, show=lambda _value: None, recover=lambda: None):
        def complete(future):
            if self.get_realized() and not self.in_destruction():
                try:
                    show(future.result())
                except (OSError, KeyError, ValueError, IndexError, subprocess.SubprocessError) as error:
                    self.status.set_text(str(error))
                    self.feedback.show()
                    recover()
            return False
        self.pool.submit(collect).add_done_callback(lambda future: GLib.idle_add(complete, future))

    def live_page(self, grid, collect, show, interval):
        scroll = grid.get_ancestor(Gtk.ScrolledWindow)
        timer = 0
        pending = False

        def visible():
            return self.get_mapped() and self.pages.get_visible_child() is scroll

        def show_if_visible(value):
            nonlocal pending
            pending = False
            if visible():
                show(value)

        def reset():
            nonlocal pending
            pending = False

        def refresh():
            nonlocal pending
            if visible() and not pending:
                pending = True
                self.schedule(collect, show_if_visible, reset)
            return True

        def update(*_args):
            nonlocal timer
            if visible() and not timer:
                refresh()
                timer = GLib.timeout_add_seconds(interval, refresh)
            elif not visible() and timer:
                GLib.source_remove(timer)
                timer = 0

        self.pages.connect('notify::visible-child', update)
        self.connect('map', update)
        self.connect('unmap', update)

    def performance(self):
        from benchmark import command
        from gpu import topology
        from metrics import cpu_busy, cpu_details, memory_audit, snapshot

        grid = self.page('performance', _('Performance'))
        output = Gtk.Label(xalign=0, yalign=0, selectable=True, wrap=True,
                           max_width_chars=68, hexpand=True)
        output.get_style_context().add_class('diagnostic')
        grid.attach(output, 0, 0, 2, 1)
        self.button(grid, 1, _('Diagnostics'), lambda: self.invoke('gpu', 'audit'))
        self.button(grid, 2, _('Browser settings'), lambda: self.invoke('browser', 'audit'))
        self.button(grid, 3, _('Cleanup audit'), lambda: self.invoke('cleanup', 'audit'))
        self.button(grid, 4, _('Power profile'), lambda: self.pages.set_visible_child_name('power'))

        self.button(grid, 5, _('Optimization plan'), lambda: self.invoke('optimize', 'plan'))
        self.button(grid, 6, _('Optimization status'), lambda: self.invoke('optimize', 'status'))
        baseline = Gtk.FileChooserButton.new(_('Baseline benchmark'), Gtk.FileChooserAction.OPEN)
        candidate = Gtk.FileChooserButton.new(_('Candidate benchmark'), Gtk.FileChooserAction.OPEN)
        self.field(grid, 7, _('Baseline benchmark'), baseline)
        self.field(grid, 8, _('Candidate benchmark'), candidate)
        comparison = self.button(grid, 9, _('Compare benchmarks'), lambda: self.invoke(
            'benchmark', 'compare', baseline.get_filename(), candidate.get_filename()))
        comparison.set_sensitive(False)
        for chooser in (baseline, candidate):
            chooser.connect('file-set', lambda _chooser: comparison.set_sensitive(
                bool(baseline.get_filename() and candidate.get_filename())))

        def collect():
            first = snapshot()
            idle_before = cpu_details()
            time.sleep(.25)
            current = memory_audit()
            idle_after = cpu_details()
            entries = {name: state['entries'] - idle_before['idle_states'][name]['entries']
                       for name, state in idle_after['idle_states'].items()
                       if name in idle_before['idle_states']}
            data = {
                _('Used memory (MiB)'): round(current['ram_used_kib'] / 1024, 1),
                _('Available memory (MiB)'): round(current['ram_available_kib'] / 1024, 1),
                _('Swap used (MiB)'): round(current['swap_used_kib'] / 1024, 1),
                'zram': current['zram'],
                _('Kernel slab (MiB)'): (round(current['meminfo_kib']['Slab'] / 1024, 1)
                                         if 'Slab' in current['meminfo_kib'] else None),
                _('CPU idle-state entries'): entries or None,
                _('Applications by PSS (MiB)'): [
                    [name, round(total['pss_kib'] / 1024, 1)]
                    for name, total in list(current['families'].items())[:12]
                    if total['sampled_pids']
                ],
                'CPU (%)': cpu_busy(first, current),
                _('Temperature (°C)'): current['cpu_temperature_c'],
                _('Discharge (W)'): current['instantaneous_discharge_w'],
                _('Power profile'): power.read_settings()['profile'],
                _('System power profile'): power.system_profile(),
                'GPU': {row['pci'] or row['card']: row['runtime_status'] for row in topology()},
                _('Top processes (PSS MiB)'): [
                    [item['name'], round(item['pss_kib'] / 1024, 1)]
                    for item in current['processes'][:8]
                ],
                _('Active user services'): command('systemctl', '--user', 'list-units', '--type=service',
                                                   '--state=running', '--no-legend', '--plain'),
            }
            watts = current['instantaneous_discharge_w']
            energy = [bat['remaining_uwh'] for bat in current['batteries'].values()]
            data[_('Estimated time remaining (h)')] = (
                round(sum(energy) / 1e6 / watts, 2)
                if watts and energy and all(value is not None for value in energy) else None)
            latest = sorted((power.state_root() / 'benchmarks').glob('*/result.json'))[-2:]
            data[_('Previous benchmark series')] = [
                [{key: row[key] for key in ('scenario', 'ram_mib', 'cpu_pct', 'battery_delta_w')}
                 for row in json.loads(path.read_text())['series']]
                for path in latest
            ]
            return data

        def show(data):
            output.set_text('\n'.join(f'{key}  {value if value is not None else "—"}'
                                      for key, value in data.items()))

        self.live_page(grid, collect, show, 15)

    def edit(self, name):
        config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'hypr/UserConfigs'
        path = config / name
        if not path.exists():
            with path.open('x'):
                pass
        Gtk.show_uri_on_window(self, path.as_uri(), Gdk.CURRENT_TIME)

    def applications(self):
        grid = self.page('applications', _('Applications'))
        self.button(grid, 0, _('Startup applications'), lambda: self.edit('hyprkill-autostart.list'))
        self.button(grid, 1, _('Browser settings'), lambda: self.invoke('browser', 'audit'))

    def keybindings(self):
        grid = self.page('keybindings', _('Keyboard shortcuts'))
        self.button(grid, 0, _('Keyboard shortcuts'), lambda: self.edit('user_keybinds.lua'))

    def maintenance(self):
        grid = self.page('system', _('System'))
        self.button(grid, 0, _('Diagnostics'), lambda: self.invoke('doctor'))
        self.button(grid, 1, _('Create backup'), lambda: self.invoke('backup'))
        self.button(grid, 2, _('Check restoration'), lambda: self.invoke('restore', '--dry-run'))
        self.button(grid, 3, _('Restore'), self.confirm_restore)

    def confirm_restore(self):
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                   buttons=Gtk.ButtonsType.OK_CANCEL,
                                   text=_('Restore the previous desktop configuration?'))
        response = dialog.run()
        dialog.destroy()
        if response == Gtk.ResponseType.OK:
            self.invoke('restore')


def main(*, quick=False):
    app_id = 'org.hyprkill.Quick' if quick else 'org.hyprkill.Control'
    GLib.set_prgname(app_id)
    app = Gtk.Application(application_id=app_id)

    def activate(application):
        window = application.get_active_window() or Control(application, quick)
        window.show_all()
        window.present()

    app.connect('activate', activate)
    return app.run([sys.argv[0]])
