import unittest

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk

from cleanix import layout


class LayoutModeTest(unittest.TestCase):
    def test_mode_wide_at_breakpoint(self):
        self.assertEqual(layout.layout_mode(1100), 'wide')

    def test_mode_narrow_below(self):
        self.assertEqual(layout.layout_mode(1099), 'narrow')

    def test_mode_small_screen(self):
        self.assertEqual(layout.layout_mode(790), 'narrow')

    def test_custom_breakpoint(self):
        self.assertEqual(layout.layout_mode(700, breakpoint=600), 'wide')


class ResponsiveRowTest(unittest.TestCase):
    def test_row_starts_horizontal(self):
        self.assertEqual(layout.ResponsiveRow().get_orientation(),
                         Gtk.Orientation.HORIZONTAL)

    def test_apply_mode_switches(self):
        row = layout.ResponsiveRow()
        row.apply_mode('narrow')
        self.assertEqual(row.get_orientation(), Gtk.Orientation.VERTICAL)
        row.apply_mode('wide')
        self.assertEqual(row.get_orientation(), Gtk.Orientation.HORIZONTAL)

    def test_add_sets_weight_and_expands(self):
        row = layout.ResponsiveRow()
        child = Gtk.Box()
        row.add(child, weight=2)
        self.assertIs(row.get_first_child(), child)
        self.assertTrue(child.get_hexpand())
        self.assertEqual(row.weight_of(child), 2)

    def test_wide_widths_follow_weights(self):
        self.assertEqual(layout.split_widths(900, [2, 1], spacing=0),
                         [600, 300])

    def test_split_widths_accounts_for_spacing(self):
        self.assertEqual(layout.split_widths(914, [1, 1], spacing=14),
                         [450, 450])


if __name__ == '__main__':
    unittest.main()
