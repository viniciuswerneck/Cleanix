#!/usr/bin/env python3
"""Captura offscreen de um diálogo do Cleanix em um tamanho de tela simulado.

Uso:
    python3 tools/screenshot_dialog.py --dialog xray --size 1024x600
    python3 tools/screenshot_dialog.py --dialog space --size 1024x600
"""

import argparse
import os
import sys
from pathlib import Path

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
from gi.repository import GLib, Gtk

import cairo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cleanix import dialogs  # noqa: E402
from cleanix.cleanixwindow import CleanixWindow  # noqa: E402


def grab(win, out):
    width = win.get_width() or 760
    height = win.get_height() or 560

    paintable = Gtk.WidgetPaintable.new(win)
    snapshot = Gtk.Snapshot.new()
    paintable.snapshot(snapshot, width, height)
    node = snapshot.to_node()

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    node.draw(cairo.Context(surface))
    surface.write_to_png(str(out))
    print(f'salvo {out} {width}x{height}')


def parse_size(value):
    try:
        width, height = value.lower().split('x', 1)
        return int(width), int(height)
    except (AttributeError, ValueError):
        raise argparse.ArgumentTypeError(
            'use o formato LARGURAxALTURA, por exemplo 1024x600')


def main():
    parser = argparse.ArgumentParser(
        description='Captura um diálogo do Cleanix em tela pequena')
    parser.add_argument('--dialog', choices=('xray', 'space'), required=True)
    parser.add_argument('--size', type=parse_size, default=(1024, 600),
                        help='tamanho simulado da tela (padrão 1024x600)')
    parser.add_argument('--out', default=None,
                        help='arquivo PNG de saída')
    args = parser.parse_args()

    width, height = args.size
    size_label = f'{width}x{height}'
    out = Path(args.out or f'/tmp/opencode/{args.dialog}-{size_label}.png')
    out.parent.mkdir(parents=True, exist_ok=True)

    # O helper de layout lê este override para simular a tela pedida.
    os.environ['CLEANIX_SCREEN_SIZE'] = size_label

    app = Gtk.Application(application_id='br.cleanix.screenshotdialog')

    def on_activate(*_args):
        win = CleanixWindow(app)
        win.set_default_size(width, height)
        win.unmaximize()
        win.present()

        if args.dialog == 'xray':
            dialog = dialogs.XRayDialog(win)
        else:
            dialog = dialogs.SpaceAnalysisDialog(win)
        dialog.present()

        def capture():
            grab(dialog, out)
            app.quit()
            return False

        GLib.timeout_add(2500, capture)

    app.connect('activate', on_activate)
    return app.run([])


if __name__ == '__main__':
    sys.exit(main())
