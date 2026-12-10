from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'common' / name) for name in ('hyprkill', 'theme', 'locale')]
from design import Design
from engine import contrast, validate_palette


class DesignTests(unittest.TestCase):
    def test_variant_contrast(self):
        design = Design()
        self.assertEqual(len(design.themes), 5)
        for variant in design.themes:
            with self.subTest(variant=variant):
                palette = design.palette(variant)
                validate_palette(palette, palette)
                for role in ('warning', 'error', 'success', 'accent'):
                    self.assertGreaterEqual(contrast(palette[role], palette['surface_alt']), 4.5)

    def test_dynamic_scope_preserves_industrial_surfaces_and_semantics(self):
        design = Design()
        base = design.palette('inferno')
        palette = design.dynamic(dict(base, accent='#9e8dff', background='#172335'))
        self.assertEqual(palette['accent'], '#9e8dff')
        for role in ('background', 'surface', 'warning', 'success', 'error', 'foreground'):
            self.assertEqual(palette[role], base[role])


class LuaTemplateTests(unittest.TestCase):
    def test_all_variants_render_only_generated_lua(self):
        from verify import generated_lua, lua_templates
        outputs = generated_lua(ROOT)
        self.assertEqual(len(outputs), 2 * len(Design().themes) + 1)
        self.assertIn(ROOT / 'common/hyprkill/design/desktop.lua', lua_templates(ROOT))
        from engine import TOKEN
        self.assertTrue(all(not TOKEN.search(text) for text in outputs.values()))


class HardwareTests(unittest.TestCase):
    def test_selects_only_advertised_internal_modes(self):
        from power import panel_mode
        monitors = [{'name':'HDMI-A-1','width':1920,'height':1080,'availableModes':['1920x1080@240Hz']},
                    {'name':'eDP-1','width':1920,'height':1080,'availableModes':
                     ['1920x1080@144.00Hz','1920x1080@60.00Hz','2560x1440@90Hz']}]
        self.assertEqual(panel_mode(monitors, 'eco'), {'output':'eDP-1','mode':'1920x1080@60.00'})
        self.assertEqual(panel_mode(monitors, 'performance')['mode'], '1920x1080@144.00')
        self.assertIsNone(panel_mode(monitors, 'balanced', 90))
        monitors[1]['mirrorOf'] = 'HDMI-A-1'
        self.assertIsNone(panel_mode(monitors, 'eco'))

    def test_discharge_ignores_charging_and_handles_current_voltage(self):
        from tempfile import TemporaryDirectory
        from telemetry import discharge
        with TemporaryDirectory() as folder:
            root = Path(folder)
            battery = root / 'BAT1'
            battery.mkdir()
            for name, value in {'type':'Battery', 'status':'Charging', 'power_now':'6000000'}.items():
                (battery / name).write_text(value)
            self.assertIsNone(discharge(root))
            (battery / 'status').write_text('Discharging')
            self.assertEqual(discharge(root), 6.0)
            (battery / 'power_now').unlink()
            (battery / 'current_now').write_text('-500000')
            (battery / 'voltage_now').write_text('12000000')
            self.assertEqual(discharge(root), 6.0)
            (battery / 'voltage_now').unlink()
            self.assertIsNone(discharge(root))


class AssetTests(unittest.TestCase):
    def test_wallpaper_pair_dimensions(self):
        from PIL import Image
        images = sorted((ROOT / 'common/hyprkill/wallpapers').glob('*.jpg'))
        self.assertEqual(len(images), 14)
        for path in images:
            height = int(path.stem.split('-')[-1])
            with Image.open(path) as image:
                self.assertEqual(image.size, (height*16//9, height))
                image.verify()

    def test_generated_gtk_tokens_disambiguate_border_width_and_colour(self):
        design = Design()
        self.assertIn('1px solid #606060', design.render(design.root / 'gtk.css'))
        self.assertIn('border_size = settings.border or 1', design.render(design.root / 'desktop.lua'))

    def test_waybar_keeps_existing_controls_and_backs_off_in_eco(self):
        from bar import configuration
        base = ROOT / 'common/config/hypr/waybar/configs/Frosted-Glass'
        system = Design().system
        normal = configuration(base, {'profile':'balanced'}, system)
        eco = configuration(base, {'profile':'eco'}, system)
        for module in ('wlr/taskbar','hyprland/workspaces','group/traygroup'):
            self.assertIn(module, normal['modules-left'])
        for module in ('cpu', 'memory', 'custom/temperature'):
            self.assertIn(module, normal['modules-left'])
        self.assertIn('custom/profile', normal['modules-right'])
        self.assertGreater(eco['custom/discharge']['interval'], normal['custom/discharge']['interval'])
        self.assertGreater(eco['cpu']['interval'], normal['cpu']['interval'])

    def test_native_eco_readers_only_replace_modules_with_real_sensors(self):
        from bar import configuration, native_eco_sensors
        from tempfile import TemporaryDirectory
        base = ROOT / 'common/config/hypr/waybar/configs/Frosted-Glass'
        config = configuration(base, {'profile': 'eco'}, Design().system)
        with TemporaryDirectory() as folder:
            sysfs = Path(folder)
            native_eco_sensors(config, sysfs)
            self.assertIn('custom/temperature', config['modules-left'])
            self.assertIn('custom/discharge', config['modules-right'])
            chip = sysfs / 'hwmon/hwmon0'
            chip.mkdir(parents=True)
            for name, value in {'name': 'coretemp', 'temp1_label': 'Package id 0',
                                'temp1_input': '46000'}.items():
                (chip / name).write_text(value)
            battery = sysfs / 'power_supply/BAT1'
            battery.mkdir(parents=True)
            (battery / 'type').write_text('Battery')
            (battery / 'power_now').write_text('5900000')
            native_eco_sensors(config, sysfs)
            self.assertIn('temperature', config['modules-left'])
            self.assertNotIn('custom/discharge', config['modules-right'])
            self.assertIn('{power:.1f}', config['battery']['format-discharging'])
