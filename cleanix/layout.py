"""Linha responsiva da tela inicial.

Acima do ponto de quebra os filhos ficam lado a lado, dividindo a largura
conforme o peso de cada um; abaixo dele a linha vira uma coluna.
"""

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gsk', '4.0')
gi.require_version('Graphene', '1.0')
from gi.repository import GLib, Graphene, Gsk, Gtk

BREAKPOINT = 1100
H = Gtk.Orientation.HORIZONTAL
V = Gtk.Orientation.VERTICAL


def layout_mode(width, breakpoint=BREAKPOINT):
    """'wide' a partir do ponto de quebra; 'narrow' abaixo dele."""
    return 'wide' if width >= breakpoint else 'narrow'


def split_widths(total, weights, spacing=0):
    """Divide ``total`` (descontado o espaçamento) proporcionalmente aos pesos."""
    usable = max(0, total - spacing * (len(weights) - 1))
    weight_sum = sum(weights) or 1
    widths = [usable * w // weight_sum for w in weights]
    widths[-1] += usable - sum(widths)
    return widths


def _translate(x, y):
    return Gsk.Transform.new().translate(Graphene.Point().init(x, y))


class _RowLayout(Gtk.LayoutManager):
    """Distribui os filhos de :class:`ResponsiveRow` por peso ou em coluna."""

    def _widths(self, row, kids, width):
        widths = split_widths(width, [row.weight_of(k) for k in kids],
                              row.spacing)
        return [max(w, k.measure(H, -1)[0]) for k, w in zip(kids, widths)]

    def do_measure(self, row, orientation, for_size):
        kids = row.visible_children()
        if not kids:
            return 0, 0, -1, -1
        gaps = row.spacing * (len(kids) - 1)
        wide = row.get_orientation() == H
        if orientation == H:
            sizes = [k.measure(H, -1) for k in kids]
            if wide:
                return (sum(s[0] for s in sizes) + gaps,
                        sum(s[1] for s in sizes) + gaps, -1, -1)
            return (max(s[0] for s in sizes), max(s[1] for s in sizes),
                    -1, -1)
        # vertical
        if wide:
            widths = (self._widths(row, kids, for_size) if for_size > 0
                      else [-1] * len(kids))
            sizes = [k.measure(V, w) for k, w in zip(kids, widths)]
            return (max(s[0] for s in sizes), max(s[1] for s in sizes),
                    -1, -1)
        sizes = [k.measure(V, for_size) for k in kids]
        return (sum(s[0] for s in sizes) + gaps,
                sum(s[1] for s in sizes) + gaps, -1, -1)

    def do_allocate(self, row, width, height, baseline):
        row.check_mode(width)
        kids = row.visible_children()
        if not kids:
            return
        if row.get_orientation() == H:
            x = 0
            for kid, kid_width in zip(kids, self._widths(row, kids, width)):
                kid.allocate(kid_width, height, -1, _translate(x, 0))
                x += kid_width + row.spacing
            return
        y = 0
        for kid in kids:
            kid_height = kid.measure(V, width)[1]
            kid.allocate(width, kid_height, -1, _translate(0, y))
            y += kid_height + row.spacing


class ResponsiveRow(Gtk.Widget):
    """Linha que divide a largura por pesos e empilha em telas estreitas."""

    __gtype_name__ = 'CleanixResponsiveRow'

    def __init__(self, spacing=14, breakpoint=BREAKPOINT):
        super().__init__()
        self.spacing = spacing
        self._breakpoint = breakpoint
        self._orientation = H
        self._weights = {}
        self._pending = None
        self.set_layout_manager(_RowLayout())

    # API parecida com Gtk.Box
    def append(self, child):
        child.set_parent(self)

    def add(self, child, weight=1):
        child.set_hexpand(True)
        self._weights[child] = weight
        self.append(child)
        return child

    def weight_of(self, child):
        return self._weights.get(child, 1)

    def get_orientation(self):
        return self._orientation

    def visible_children(self):
        kids = []
        child = self.get_first_child()
        while child is not None:
            if child.get_visible():
                kids.append(child)
            child = child.get_next_sibling()
        return kids

    def apply_mode(self, mode):
        orientation = H if mode == 'wide' else V
        if orientation != self._orientation:
            self._orientation = orientation
            self.queue_resize()

    def check_mode(self, width):
        """Chamado na alocação: agenda a troca de modo fora do allocate."""
        mode = layout_mode(width, self._breakpoint)
        current = 'wide' if self._orientation == H else 'narrow'
        if mode == current or self._pending == mode:
            return

        def run():
            self._pending = None
            self.apply_mode(mode)
            return GLib.SOURCE_REMOVE

        self._pending = mode
        GLib.idle_add(run)

    def do_dispose(self):
        child = self.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            child.unparent()
            child = nxt
        self._weights.clear()
