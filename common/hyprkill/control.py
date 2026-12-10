"""Native GTK control centre for the existing Hyprland session."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

from theme import ROOT, Theme
from design import Design
import power
from hyprixe_i18n import _


class Control(Gtk.ApplicationWindow):
    def __init__(self, application):
        super().__init__(application=application, title='HyprKILL')
        self.set_default_size(710, 620)
        self.get_style_context().add_class('hyprkill')
        self.provider = Gtk.CssProvider()
        self.reload_css()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.manager = Theme()
        self.prefs = power.read_settings()
        self.panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=18)
        self.add(self.panel)
        self.pages = Gtk.Stack(transition_type=Gtk.StackTransitionType.NONE)
        switch = Gtk.StackSwitcher(stack=self.pages)
        self.panel.pack_start(switch, False, False, 0)
        self.panel.pack_start(self.pages, True, True, 0)
        self.status = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.panel.pack_end(self.status, False, False, 0)
        self.appearance()
        self.device()
        self.maintenance()

    def reload_css(self):
        manager = Theme()
        palette_path = manager.current / 'palette.json'
        palette = json.loads(palette_path.read_text()) if manager.read() else None
        css = manager.design.render(ROOT / 'design/gtk.css', palette)
        self.provider.load_from_data(css.encode())

    def page(self, name):
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        content = Gtk.Grid(row_spacing=12, column_spacing=16, margin=5)
        scroll.add(content)
        self.pages.add_titled(scroll, name, name)
        return content

    def button(self, grid, row, name, callback):
        button = Gtk.Button(label=name, halign=Gtk.Align.START)
        button.connect('clicked', lambda _button: callback())
        grid.attach(button, 1, row, 1, 1)
        return button

    def field(self, grid, row, name, widget):
        grid.attach(Gtk.Label(label=name, xalign=0), 0, row, 1, 1)
        grid.attach(widget, 1, row, 1, 1)

    def invoke(self, *args):
        executable = Path.home() / '.local/bin/hyprkill'
        self.work(lambda: subprocess.run([str(executable), *args], capture_output=True,
                                         text=True, timeout=100, check=True).stdout.strip())

    def work(self, callback):
        self.pages.set_sensitive(False)
        self.status.set_text('')
        future = self.pool.submit(callback)
        future.add_done_callback(lambda result: GLib.idle_add(self.finish, result))

    def finish(self, result):
        try:
            value = result.result()
            self.status.set_text(value if isinstance(value, str) else _('Applied'))
            self.reload_css()
            settings = self.manager.load_state() or {}
            image = settings.get('wallpaper')
            if image and Path(image).is_file():
                self.wallpaper.set_filename(image)
                self.update_preview(image)
        except subprocess.CalledProcessError as error:
            self.status.set_text((error.stderr or error.stdout or str(error)).strip())
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.status.set_text(str(error))
        self.pages.set_sensitive(True)
        return False

    def appearance(self):
        grid = self.page(_('Appearance'))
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
        controls = {}
        for row, (key, name, default, step) in enumerate((
                ('bar', _('Waybar height'), 28, 1), ('opacity', _('Window opacity'), 1, .01),
                ('border', _('Border width'), 1, 1), ('inner', _('Inner gaps'), 3, 1),
                ('outer', _('Outer gaps'), 8, 1)), 3):
            lower, upper = power.SETTINGS[key]
            widget = Gtk.SpinButton.new_with_range(lower, upper, step)
            widget.set_value(self.prefs.get(key, default))
            controls[key] = widget
            self.field(grid, row, name, widget)
        animations = Gtk.CheckButton(label=_('Animations'), active=self.prefs.get('animations', True))
        grid.attach(animations, 1, 8, 1, 1)

        def apply():
            values = {key: widget.get_value() if key == 'opacity' else widget.get_value_as_int()
                      for key, widget in controls.items()}
            values['animations'] = animations.get_active()
            self.work(lambda: power.reconfigure(settings=values))

        self.button(grid, 9, _('Apply'), apply)
        self.button(grid, 10, _('Restore default theme'), lambda: self.invoke('theme', 'default'))

    def update_preview(self, path):
        try:
            self.preview.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 185, 140, True))
        except GLib.Error:
            self.preview.clear()

    def device(self):
        grid = self.page(_('System'))
        combo = Gtk.ComboBoxText()
        for name in power.PROFILES:
            combo.append(name, name.upper())
        combo.set_active_id(self.prefs['profile'])
        self.field(grid, 0, _('Power profile'), combo)
        combo.connect('changed', lambda box: self.invoke('power', 'set', box.get_active_id()))
        automatic = Gtk.CheckButton(label=_('Automatic power profiles'), active=self.prefs.get('auto', False))
        automatic.connect('toggled', lambda widget: self.invoke('power', 'auto', 'on' if widget.get_active() else 'off'))
        grid.attach(automatic, 1, 1, 1, 1)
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
        self.field(grid, 2, _('Balanced refresh rate'), modes)
        def select_refresh(box):
            hz = float(box.get_active_id())
            self.work(lambda: power.reconfigure(settings={'refresh': hz}))
        modes.connect('changed', select_refresh)
        for row, (label, command) in enumerate((
                (_('Display projection'), 'hyprixe-display'), (_('Network menu'), 'hyprixe-network'),
                ('Bluetooth', 'hyprixe-bluetooth'), (_('Audio'), 'hyprixe-audio'),
                (_('Brightness'), 'hyprixe-brightness-popup')), 3):
            args = ['--toggle'] if command == 'hyprixe-brightness-popup' else []
            self.button(grid, row, label, lambda command=command, args=args: self.work(
                lambda: subprocess.Popen([command, *args], start_new_session=True) and ''))

    def maintenance(self):
        grid = self.page(_('Maintenance'))
        config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'hypr/UserConfigs'

        def edit(path, initial=''):
            if not path.exists():
                with path.open('x') as output:
                    output.write(initial)
            Gtk.show_uri_on_window(self, path.as_uri(), Gdk.CURRENT_TIME)

        self.button(grid, 0, _('Keyboard shortcuts'), lambda: edit(config / 'user_keybinds.lua'))
        self.button(grid, 1, _('Startup applications'), lambda: edit(config / 'hyprkill-autostart.list'))
        self.button(grid, 2, _('Diagnostics'), lambda: self.invoke('doctor'))
        self.button(grid, 3, _('Create backup'), lambda: self.invoke('backup'))
        self.button(grid, 4, _('Check restoration'), lambda: self.invoke('restore', '--dry-run'))
        self.button(grid, 5, _('Restore'), self.confirm_restore)

    def confirm_restore(self):
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                   buttons=Gtk.ButtonsType.OK_CANCEL,
                                   text=_('Restore the previous desktop configuration?'))
        response = dialog.run()
        dialog.destroy()
        if response == Gtk.ResponseType.OK:
            self.invoke('restore')


def main():
    app = Gtk.Application(application_id='org.hyprkill.Control')
    app.connect('activate', lambda application: (application.get_active_window() or Control(application)).show_all())
    return app.run([sys.argv[0]])
