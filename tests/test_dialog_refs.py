"""Todo diálogo chamado pela interface existe.

Regressão: o commit 0187ac4 removeu MemoryDialog e StartupAppsDialog por
engano, e "Liberar memória" e "Aplicativos de inicialização" passaram a
levantar AttributeError/NameError ao serem clicados.
"""

import ast
import unittest
from pathlib import Path

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk

from cleanix import dialogs

PKG = Path(__file__).resolve().parents[1] / 'cleanix'


class DialogRefsTest(unittest.TestCase):
    def test_window_uses_only_existing_dialogs(self):
        tree = ast.parse((PKG / 'cleanixwindow.py').read_text('utf-8'))
        used = {
            node.attr for node in ast.walk(tree)
            if isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name) and node.value.id == 'dialogs'
        }
        missing = sorted(name for name in used if not hasattr(dialogs, name))
        self.assertEqual(missing, [])

    def test_dialog_classes_named_in_dialogs_module_exist(self):
        tree = ast.parse((PKG / 'dialogs.py').read_text('utf-8'))
        names = {
            node.id for node in ast.walk(tree)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
            and node.id.endswith('Dialog')
        }
        missing = sorted(name for name in names if not hasattr(dialogs, name))
        self.assertEqual(missing, [])

    def test_memory_and_startup_dialogs_are_windows(self):
        self.assertTrue(issubclass(dialogs.MemoryDialog, Gtk.Window))
        self.assertTrue(issubclass(dialogs.StartupAppsDialog, Gtk.Window))


if __name__ == '__main__':
    unittest.main()
