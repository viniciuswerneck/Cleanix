import re
import unittest
from pathlib import Path

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk

from cleanix import icons, theme

PKG = Path(__file__).resolve().parents[1] / 'cleanix'
ICON_DIR = PKG / 'icons'
USE = re.compile(r"icons\.(?:image|tile|button_content)\(\s*'([\w-]+)'")


class IconFilesTest(unittest.TestCase):
    def test_every_svg_uses_current_color(self):
        svgs = sorted(ICON_DIR.glob('*.svg'))
        self.assertTrue(svgs)
        for svg in svgs:
            text = svg.read_text(encoding='utf-8')
            self.assertIn('currentColor', text, svg.name)
            self.assertNotRegex(text, r'#[0-9a-fA-F]{3,6}\b', svg.name)

    def test_names_match_files(self):
        self.assertEqual(icons.ICON_NAMES,
                         frozenset(p.stem for p in ICON_DIR.glob('*.svg')))

    def test_license_shipped(self):
        text = (ICON_DIR / 'LICENSE.lucide').read_text(encoding='utf-8')
        self.assertIn('ISC', text)


class SvgForTest(unittest.TestCase):
    def test_svg_for_replaces_color(self):
        data = icons.svg_for('check', '#2ad07a')
        self.assertIn(b'#2ad07a', data)
        self.assertNotIn(b'currentColor', data)

    def test_unknown_name_falls_back(self):
        with self.assertLogs('cleanix.icons', level='WARNING'):
            data = icons.svg_for('nao-existe', '#ffffff')
        self.assertEqual(data, icons.svg_for('circle-help', '#ffffff'))


class WidgetTest(unittest.TestCase):
    def test_image_renders_at_size(self):
        img = icons.image('house', 'orange', 24)
        self.assertIsInstance(img, Gtk.Image)
        self.assertEqual(img.get_pixel_size(), 24)
        self.assertIsNotNone(img.get_paintable())

    def test_tile_has_tone_classes(self):
        tile = icons.tile('cpu', 'purple')
        self.assertIn('icon-tile', tile.get_css_classes())
        self.assertIn('tone-purple', tile.get_css_classes())
        self.assertIsInstance(tile.get_first_child(), Gtk.Image)

    def test_tile_does_not_expand(self):
        tile = icons.tile('cpu', 'purple')
        self.assertFalse(tile.compute_expand(Gtk.Orientation.HORIZONTAL))

    def test_button_content_has_icon_and_label(self):
        box = icons.button_content('lock', 'Detalhes')
        first = box.get_first_child()
        self.assertIsInstance(first, Gtk.Image)
        self.assertEqual(first.get_next_sibling().get_text(), 'Detalhes')

    def test_scale_change_keeps_icon_from_set_icon(self):
        img = icons.image('house', 'orange', 18)
        icons.set_icon(img, 'check', 'green')
        expected = img.get_paintable()
        img.notify('scale-factor')
        self.assertIs(img.get_paintable(), expected)

    def test_strict_mode_raises_on_unknown_name(self):
        import os
        os.environ['CLEANIX_STRICT_ICONS'] = '1'
        try:
            with self.assertRaises(ValueError):
                icons.svg_for('nao-existe', '#ffffff')
        finally:
            del os.environ['CLEANIX_STRICT_ICONS']

    def test_rendering_uses_no_deprecated_api(self):
        # O PyGObject avisa cada API obsoleta só uma vez por processo; por isso
        # a renderização roda num processo novo, isolado dos outros testes.
        import subprocess
        import sys
        code = (
            'import warnings\n'
            'from cleanix import icons\n'
            'with warnings.catch_warnings(record=True) as caught:\n'
            '    warnings.simplefilter("always")\n'
            '    icons.image("house", "blue", 20)\n'
            'print(sum(1 for w in caught\n'
            '          if issubclass(w.category, DeprecationWarning)\n'
            '          and w.filename.endswith("icons.py")))\n'
        )
        out = subprocess.run([sys.executable, '-c', code], cwd=PKG.parent,
                             capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip().splitlines()[-1], '0')

    def test_unknown_tone_is_rejected(self):
        with self.assertRaises(KeyError):
            icons.image('house', 'magenta')


class UsedNamesTest(unittest.TestCase):
    def test_used_names_exist(self):
        used = set()
        for py in PKG.glob('*.py'):
            used.update(USE.findall(py.read_text(encoding='utf-8')))
        missing = sorted(used - icons.ICON_NAMES)
        self.assertEqual(missing, [])

    def test_tone_css_exists_for_every_tone(self):
        css = (PKG / 'styles.css').read_text(encoding='utf-8')
        for tone in theme.TONES:
            self.assertIn(f'.tone-{tone}', css)


if __name__ == '__main__':
    unittest.main()
