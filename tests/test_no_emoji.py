"""Nenhum pictograma emoji (nem símbolo solto usado como ícone) na interface.

Os relatórios exportados (HTML e resumo para suporte, em ``xray.py``) ficam de
fora, por decisão do desenho de 2026-12-01.
"""

import ast
import re
import unittest
from pathlib import Path

from cleanix import dialogs, icons, theme

PKG = Path(__file__).resolve().parents[1] / 'cleanix'
UI_FILES = ('cleanixwindow.py', 'dialogs.py', 'xray.py')
EXCLUDED_FUNCS = {'build_report_html', 'build_support_summary'}
PICTO = re.compile('[\U0001F000-\U0001FAFF⬀-⯿️]')
LONE_ICON = {'✕', '▢', '⬤', '▸', '▾', '–'}


def _excluded_ranges(tree):
    ranges = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in EXCLUDED_FUNCS:
            ranges.append((node.lineno, node.end_lineno))
    return ranges


def offending(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    skip = _excluded_ranges(tree)
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        if any(a <= node.lineno <= b for a, b in skip):
            continue
        text = node.value
        if PICTO.search(text) or text in LONE_ICON:
            found.append(f'{path.name}:{node.lineno}: {text[:30]!r}')
    return found


class NoEmojiTest(unittest.TestCase):
    def test_ui_has_no_pictographic_emoji(self):
        found = []
        for name in UI_FILES:
            found += offending(PKG / name)
        self.assertEqual(found, [])

    def test_category_icons_are_named_icons(self):
        for key, value in dialogs.CATEGORY_ICONS.items():
            self.assertIsInstance(value, tuple, key)
            name, tone = value
            self.assertIn(name, icons.ICON_NAMES, key)
            self.assertIn(tone, theme.TONES, key)


if __name__ == '__main__':
    unittest.main()
