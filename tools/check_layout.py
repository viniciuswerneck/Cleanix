#!/usr/bin/env python3
"""Confere a estrutura da tela inicial do Cleanix."""

import os
import sys
import traceback

# nome de ícone inexistente vira erro (em vez de aviso + ícone genérico)
os.environ['CLEANIX_STRICT_ICONS'] = '1'

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))

import gi

gi.require_version('Gtk', '4.0')
from gi.repository import GLib, Gtk

from cleanix.cleanixwindow import CleanixWindow

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from screenshot_dialog import FACTORIES  # noqa: E402

errors = []
original_hook = sys.excepthook


def hook(exc_type, exc, tb):
    errors.append(''.join(traceback.format_exception(exc_type, exc, tb)))
    original_hook(exc_type, exc, tb)


sys.excepthook = hook


def walk(widget):
    yield widget
    child = widget.get_first_child()
    while child is not None:
        yield from walk(child)
        child = child.get_next_sibling()


app = Gtk.Application(application_id='br.cleanix.CheckLayout')
state = {}


def on_activate(_app):
    win = CleanixWindow(app)
    win.present()
    state['win'] = win

    def check():
        try:
            labels = [w for w in walk(win) if isinstance(w, Gtk.Label)]
            state['card_titles'] = [
                label.get_text() for label in labels
                if 'card-title' in label.get_css_classes()
            ]
            state['texts'] = [label.get_text() for label in labels]
            state['checks'] = [w for w in walk(win)
                               if isinstance(w, Gtk.CheckButton)]
            state['review_label'] = win.cleanup_review_btn.get_label()
            state['cpu_now'] = win.cpu_now_label.get_text()
            state['cat_rows'] = sorted(win.cat_rows)
            state['results'] = {k: v.available for k, v in win.results.items()}
            state['shortcuts'] = len([w for w in walk(win)
                                      if 'shortcut' in w.get_css_classes()])
            state['metrics'] = {k: v[0].get_text()
                                for k, v in win.metric_labels.items()}
            # troca de idioma reconstrói a tela sem traceback
            win._apply_language('en')
            state['titles_en'] = [
                w.get_text() for w in walk(win) if isinstance(w, Gtk.Label)
                and 'card-title' in w.get_css_classes()]
            state['cpu_after_lang'] = win.metric_labels['cpu'][0].get_text()
            win._apply_language('pt_BR')
            # ocupado: ações que dependem da varredura ficam desativadas,
            # inclusive depois de reconstruir a tela trocando o idioma
            win._set_busy(True)
            win._apply_language('en')
            state['busy_sensitive'] = [
                b.get_sensitive() for b in [win.cleanup_review_btn]
                + [w for w in walk(win) if 'shortcut' in w.get_css_classes()
                   and getattr(w, '_needs_scan', False)]]
            win._apply_language('pt_BR')
            win._set_busy(False)
            # métricas de disco e memória não dependem da varredura
            fresh = CleanixWindow(app)
            state['fresh_metrics'] = {
                k: v[0].get_text() for k, v in fresh.metric_labels.items()
                if k != 'cpu'}
            fresh.destroy()
            # todos os ícones dos estados de saúde e dos diálogos existem
            for health in ('warn', 'bad', 'ok'):
                win._set_health(health)
            state['dialogs'] = []
            for name, factory in FACTORIES.items():
                dialog = factory(win)
                if name == 'xray':
                    for card in (dialog.bios_card, dialog.prog_card):
                        dialog._toggle_card(card, True)
                        dialog._toggle_card(card, False)
                dialog.destroy()
                state['dialogs'].append(name)
        finally:
            app.quit()
        return GLib.SOURCE_REMOVE

    GLib.timeout_add(2800, check)


app.connect('activate', on_activate)
app.run([])

print('resultado:', state)
failures = []
expected = ['Categorias de limpeza', 'Desempenho ao vivo', 'Armazenamento',
            'Últimas Ações']
expected_en = ['Cleanup categories', 'Live performance', 'Storage']
if errors:
    failures.append(f'{len(errors)} traceback(s)')
if state.get('card_titles') != expected:
    failures.append(f"ordem dos painéis: {state.get('card_titles')}")
if state.get('shortcuts') != 3:
    failures.append(f"atalhos: {state.get('shortcuts')}")
review = state.get('review_label') or ''
if review != 'Revisar e limpar' and not review.startswith('Revisar e limpar · '):
    failures.append(f"botão principal: {review!r}")
if '—' in state.get('metrics', {}).values():
    failures.append(f"métrica sem valor: {state.get('metrics')}")
if state.get('titles_en', [])[:3] != expected_en:
    failures.append(f"títulos após trocar idioma: {state.get('titles_en')}")
if state.get('checks'):
    failures.append('ainda há checkboxes na tela inicial')
if 'agora' not in state.get('cpu_now', ''):
    failures.append(f"rótulo da CPU: {state.get('cpu_now')!r}")
expected_cats = ['apt', 'browsers', 'fontconfig', 'mesa_shader',
                  'pip_cache', 'thumbnails', 'tmp', 'trash']
if state.get('cpu_after_lang') in ('Loading…', 'Carregando…', None):
    failures.append(f"CPU após trocar idioma: {state.get('cpu_after_lang')!r}")
busy = state.get('busy_sensitive', [])
if len(busy) != 2 or any(busy):
    failures.append(f"ações ativas durante varredura: {busy}")
if any(v in ('Carregando…', '—') for v in state.get('fresh_metrics', {}).values()):
    failures.append(f"métricas sem dados na abertura: {state.get('fresh_metrics')}")
if len(state.get('dialogs', [])) != len(FACTORIES):
    failures.append(f"diálogos montados: {state.get('dialogs')}")
if state.get('cat_rows') != expected_cats:
    failures.append(f"categorias: {state.get('cat_rows')}")

if failures:
    print('FALHAS:', '; '.join(failures))
    for error in errors:
        print(error)
    sys.exit(1)
print('OK: tela inicial (direção B)')
