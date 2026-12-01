"""Ícones SVG próprios (Lucide, licença ISC) coloridos pela paleta.

Os SVGs de ``cleanix/icons/`` usam ``currentColor``. Em vez do recolorimento
simbólico do GTK (que aplica ``fill`` e estragaria ícones de traço), cada ícone
é renderizado já na cor do tom, no tamanho real em pixels (com o fator de
escala da tela), e entregue como ``Gtk.Image``.
"""

import logging
import os
from functools import lru_cache
from pathlib import Path

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gdk, GdkPixbuf, Gtk

from . import theme

log = logging.getLogger(__name__)

ICON_DIR = Path(__file__).with_name('icons')
ICON_NAMES = frozenset(p.stem for p in ICON_DIR.glob('*.svg'))
FALLBACK = 'circle-help'


@lru_cache(maxsize=None)
def _source(name):
    return (ICON_DIR / f'{name}.svg').read_bytes()


def svg_for(name, color):
    """SVG do ícone com ``currentColor`` trocado por ``color``."""
    if name not in ICON_NAMES:
        if os.environ.get('CLEANIX_STRICT_ICONS'):
            raise ValueError(f'ícone desconhecido: {name}')
        log.warning('ícone desconhecido: %s', name)
        name = FALLBACK
    return _source(name).replace(b'currentColor', color.encode('ascii'))


@lru_cache(maxsize=512)
def _texture(name, color, px):
    loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.set_size(px, px)
    loader.write(svg_for(name, color))
    loader.close()
    pixbuf = loader.get_pixbuf()
    fmt = (Gdk.MemoryFormat.R8G8B8A8 if pixbuf.get_has_alpha()
           else Gdk.MemoryFormat.R8G8B8)
    return Gdk.MemoryTexture.new(pixbuf.get_width(), pixbuf.get_height(), fmt,
                                 pixbuf.read_pixel_bytes(),
                                 pixbuf.get_rowstride())


def _render(img, name, color, size):
    # guarda o ícone atual: a troca de escala re-renderiza este, não o inicial
    img._cleanix_icon = (name, color, size)
    scale = max(1, img.get_scale_factor())
    img.set_from_paintable(_texture(name, color, size * scale))
    img.set_pixel_size(size)


def image(name, tone='on', size=18):
    """``Gtk.Image`` com o ícone ``name`` na cor do tom ``tone``."""
    color = theme.TONES[tone]
    img = Gtk.Image()
    img.set_valign(Gtk.Align.CENTER)
    _render(img, name, color, size)
    img.connect('notify::scale-factor',
                lambda w, _p: _render(w, *w._cleanix_icon))
    return img


def set_icon(img, name, tone='on', size=None):
    """Troca o ícone de uma imagem criada por :func:`image`."""
    size = size or img.get_pixel_size()
    _render(img, name, theme.TONES[tone], size)


def tile(name, tone, size=17):
    """"Pastilha": quadrado arredondado tingido com o ícone no centro."""
    box = Gtk.Box()
    box.add_css_class('icon-tile')
    box.add_css_class(f'tone-{tone}')
    box.set_halign(Gtk.Align.CENTER)
    box.set_valign(Gtk.Align.CENTER)
    # explícito: impede que o hexpand do ícone se propague para a pastilha
    box.set_hexpand(False)
    box.set_vexpand(False)
    child = image(name, tone, size)
    child.set_hexpand(True)
    child.set_halign(Gtk.Align.CENTER)
    box.append(child)
    return box


def button_content(name, label, tone='on'):
    """Ícone + rótulo para ``Gtk.Button.set_child``."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    box.set_halign(Gtk.Align.CENTER)
    box.append(image(name, tone, 16))
    text = Gtk.Label(label=label)
    text.set_use_underline(False)
    box.append(text)
    return box
