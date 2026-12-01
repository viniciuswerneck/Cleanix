import re
import unittest
from pathlib import Path

from cleanix import scanner, theme

PKG = Path(__file__).resolve().parents[1] / 'cleanix'
CSS = PKG / 'styles.css'
DEFINE = re.compile(r'^@define-color\s+(\w+)\s+(#[0-9a-fA-F]{6});\s*$')
HEX = re.compile(r'#[0-9a-fA-F]{3,8}\b')


class ThemeTest(unittest.TestCase):
    def test_css_defines_every_color(self):
        css = {}
        for line in CSS.read_text(encoding='utf-8').splitlines():
            match = DEFINE.match(line.strip())
            if match:
                css[match.group(1)] = match.group(2).lower()
        expected = {k: v.lower() for k, v in theme.COLORS.items()}
        self.assertEqual(css, expected)

    def test_no_literal_hex_outside_define_color(self):
        bad = [
            f'{n}: {line.strip()}'
            for n, line in enumerate(
                CSS.read_text(encoding='utf-8').splitlines(), 1)
            if not line.strip().startswith('@define-color')
            and HEX.search(line)
        ]
        self.assertEqual(bad, [])

    def test_no_literal_hex_in_ui_python(self):
        bad = []
        for name in ('cleanixwindow.py', 'charts.py', 'dialogs.py'):
            for n, line in enumerate(
                    (PKG / name).read_text(encoding='utf-8').splitlines(), 1):
                if re.search(r"#[0-9a-fA-F]{6}\b", line):
                    bad.append(f'{name}:{n}')
        self.assertEqual(bad, [])

    def test_category_colors_cover_categories(self):
        self.assertGreaterEqual(len(theme.CATEGORY_COLORS),
                                len(scanner.build_categories()))

    def test_tones_resolve_to_palette(self):
        for tone in ('orange', 'green', 'blue', 'purple', 'amber', 'red',
                     'neutral', 'on', 'active'):
            self.assertRegex(theme.TONES[tone], r'^#[0-9a-fA-F]{6}$')

    def test_hex_rgb(self):
        self.assertEqual(theme.hex_rgb('#ff0000'), (1.0, 0.0, 0.0))


if __name__ == '__main__':
    unittest.main()
