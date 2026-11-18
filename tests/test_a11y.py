import ast
import unittest
from pathlib import Path

import gi
gi.require_version('Gdk', '4.0')
from gi.repository import Gdk, Gtk

from cleanix import dialogs


class DialogSizeTest(unittest.TestCase):
    def test_fits_height_on_small_workarea(self):
        self.assertEqual(
            dialogs.dialog_size_for_workarea(760, 620, 1024, 600), (760, 560))

    def test_keeps_natural_height_and_clamps_width(self):
        self.assertEqual(
            dialogs.dialog_size_for_workarea(1080, -1, 1024, 560), (984, -1))

    def test_keeps_size_when_screen_is_big(self):
        self.assertEqual(
            dialogs.dialog_size_for_workarea(520, 320, 1920, 1080), (520, 320))

    def test_never_below_usable_minimum(self):
        self.assertEqual(
            dialogs.dialog_size_for_workarea(520, 320, 400, 300), (480, 360))

    def test_compact_margin(self):
        self.assertEqual(dialogs.dialog_margin(560), 12)
        self.assertEqual(dialogs.dialog_margin(1080), 18)

    def test_workarea_reserves_panel_space(self):
        self.assertEqual(dialogs.workarea_from_geometry(1024, 600), (1024, 520))
        self.assertEqual(dialogs.workarea_from_geometry(1024, 400), (1024, 360))

    def test_screen_size_override(self):
        self.assertEqual(dialogs.parse_screen_size('1024x600'), (1024, 600))
        self.assertIsNone(dialogs.parse_screen_size('grande'))
        self.assertIsNone(dialogs.parse_screen_size('1024'))

    def test_detail_height_shrinks_only_on_short_screens(self):
        self.assertEqual(dialogs.detail_area_height(220, 560), 160)
        self.assertEqual(dialogs.detail_area_height(160, 560), 120)
        self.assertEqual(dialogs.detail_area_height(220, 1080), 220)


class KeyboardTest(unittest.TestCase):
    def test_escape_and_ctrl_w_close(self):
        self.assertTrue(dialogs.is_close_key(Gdk.KEY_Escape, 0))
        self.assertTrue(dialogs.is_close_key(
            Gdk.KEY_w, Gdk.ModifierType.CONTROL_MASK))
        self.assertTrue(dialogs.is_close_key(
            Gdk.KEY_W, Gdk.ModifierType.CONTROL_MASK))

    def test_other_keys_do_not_close(self):
        self.assertFalse(dialogs.is_close_key(Gdk.KEY_w, 0))
        self.assertFalse(dialogs.is_close_key(
            Gdk.KEY_q, Gdk.ModifierType.CONTROL_MASK))


class SafeDefaultTest(unittest.TestCase):
    def test_prefers_non_destructive_button(self):
        classes = [['btn-secondary'], ['btn-danger']]
        self.assertEqual(dialogs.safe_default_index(classes), 0)

    def test_skips_dangerous_and_green_actions(self):
        self.assertIsNone(dialogs.safe_default_index([['btn-danger']]))
        self.assertIsNone(dialogs.safe_default_index([['btn-green']]))

    def test_picks_later_safe_button(self):
        classes = [['btn-danger'], ['btn-secondary']]
        self.assertEqual(dialogs.safe_default_index(classes), 1)

    def test_empty_list_has_no_default(self):
        self.assertIsNone(dialogs.safe_default_index([]))


class FakeWidget:
    def __init__(self):
        self.properties = []
        self.tooltip = None

    def update_property(self, properties, values):
        self.properties.append((properties, values))

    def set_tooltip_text(self, text):
        self.tooltip = text


class A11yLabelTest(unittest.TestCase):
    def test_sets_accessible_label(self):
        widget = FakeWidget()
        dialogs.a11y_label(widget, 'Fechar janela')
        self.assertEqual(widget.properties[0][1], ['Fechar janela'])
        self.assertEqual(widget.properties[0][0],
                         [dialogs.Gtk.AccessibleProperty.LABEL])
        self.assertIsNone(widget.tooltip)

    def test_sets_tooltip_only_when_asked(self):
        widget = FakeWidget()
        dialogs.a11y_label(widget, 'Fechar janela', tooltip=True)
        self.assertEqual(widget.tooltip, 'Fechar janela')


if __name__ == '__main__':
    unittest.main()


class DialogKeyWiringTest(unittest.TestCase):
    def test_every_dialog_installs_keys(self):
        tree = ast.parse(Path(dialogs.__file__).read_text(encoding='utf-8'))
        missing = []
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            bases = [ast.unparse(base) for base in node.bases]
            if not any(base.endswith('Gtk.Window') for base in bases):
                continue
            init = next((item for item in node.body
                         if isinstance(item, ast.FunctionDef)
                         and item.name == '__init__'), None)
            if init is None:
                continue
            calls = [ast.unparse(item.func) for item in ast.walk(init)
                     if isinstance(item, ast.Call)]
            if 'install_dialog_keys' not in calls:
                missing.append(node.name)
        self.assertEqual(missing, [])


class FocusCssTest(unittest.TestCase):
    def test_custom_controls_show_focus(self):
        css = (Path(dialogs.__file__).parent / 'styles.css').read_text(
            encoding='utf-8')
        for selector in ('.side-item:focus-visible',
                         '.xray-card-header:focus-visible',
                         '.win-btn:focus-visible'):
            self.assertIn(selector, css)


class A11yKeysTest(unittest.TestCase):
    def tearDown(self):
        from cleanix import i18n
        i18n.set_language('pt_BR')

    def test_new_keys_exist_in_every_language(self):
        from cleanix import i18n
        for code in i18n.LANGUAGES:
            catalog = i18n.catalog_keys(code)
            for key in ('a11y.minimize', 'a11y.maximize', 'a11y.close',
                        'a11y.expand', 'a11y.collapse'):
                self.assertIn(key, catalog, f'{code}: {key}')


class XRayResponsiveTest(unittest.TestCase):
    def test_xray_actions_use_wrapping_flowbox(self):
        import inspect
        source = inspect.getsource(dialogs.XRayDialog)
        self.assertGreaterEqual(source.count('make_flow('), 2)
        self.assertIn('adaptive_detail_height', source)
        self.assertIn('current_dialog_margin', source)


class SpaceResponsiveTest(unittest.TestCase):
    def test_space_controls_wrap(self):
        import inspect
        source = inspect.getsource(dialogs.SpaceAnalysisDialog)
        self.assertIn('make_flow(', source)
        self.assertIn('current_dialog_margin', source)


class ConfirmDefaultTest(unittest.TestCase):
    @unittest.skipUnless(Gdk.Display.get_default(), 'sem display')
    def test_confirm_defaults_to_cancel(self):
        dialog = dialogs.build_confirm_dialog('Titulo', 'Mensagem', 'Limpar')
        self.assertEqual(dialog.get_cancel_button(), 0)
        self.assertEqual(dialog.get_default_button(), 0)


class FlowFocusTest(unittest.TestCase):
    @unittest.skipUnless(Gdk.Display.get_default(), 'sem display')
    def test_flow_children_are_not_focusable(self):
        flow = dialogs.make_flow(2)
        button = Gtk.Button(label='x')
        dialogs.flow_append(flow, button)
        child = button.get_parent()
        self.assertIsNotNone(child)
        self.assertFalse(child.get_focusable())


class DefaultButtonTest(unittest.TestCase):
    def test_explicit_default_is_applied(self):
        class FakeWindow:
            def __init__(self):
                self.default = None

            def set_default_widget(self, widget):
                self.default = widget

        safe = object()
        danger = object()
        window = FakeWindow()
        dialogs.apply_default_button(window, [danger, safe], default=safe)
        self.assertIs(window.default, safe)

    def test_every_call_site_passes_explicit_default(self):
        tree = ast.parse(Path(dialogs.__file__).read_text(encoding='utf-8'))
        missing = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if ast.unparse(node.func) == 'install_dialog_keys':
                if not any(kw.arg == 'default' for kw in node.keywords):
                    missing.append(node.lineno)
        self.assertEqual(missing, [])
