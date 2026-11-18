# Acessibilidade básica e responsividade — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fechar os itens 2.4 (foco/teclado e rótulos) e 1.3 (Raio-X e diálogos em telas pequenas) do roadmap, com alvo mínimo de 1024×600.

**Architecture:** Helpers puros em `cleanix/dialogs.py` concentram cálculo de tamanho, teclado e rótulos acessíveis; cada diálogo apenas os aplica. As barras densas do Raio-X e da Análise de espaço passam a usar `Gtk.FlowBox`, que quebra linha sem esconder controles.

**Tech Stack:** Python 3.12+, GTK4 (PyGObject), unittest, harnesses offscreen existentes.

**Spec:** `docs/superpowers/specs/2026-11-17-cleanix-a11y-responsive-design.md`

## Global Constraints

- Sem dependências novas; apenas GTK4/PyGObject já usados.
- Alvo mínimo de tela útil: **1024×600**; todo controle deve continuar alcançável.
- Zero mudança em limpeza, allowlist ou segurança; **Enter nunca** aciona ação destrutiva.
- Textos de interface novos existem nos três catálogos (`pt_BR`, `en`, `es`) com as mesmas chaves.
- Escopo A: sem atalhos Ctrl+1…6/F5/Ctrl+Q e sem auditoria AT-SPI.
- Verificação final: `python3 -m unittest discover -s tests` verde.

## Review Focus

- **Enter em ação destrutiva:** com foco na janela (sem botão focado), Enter não pode limpar/excluir; o default só aponta para botão seguro.
- **Tela 1024×600:** nenhum botão do Raio-X/Análise de espaço pode ficar cortado ou fora de alcance.
- **Controle só-ícone:** botões `– ▢ ✕`, cabeçalhos de cartão e busca precisam de nome acessível legível, não só tooltip.
- **Esc/Ctrl+W:** todo diálogo fecha por teclado, inclusive os que já existiam e os criados dentro da Análise de espaço.
- **Foco invisível:** menu lateral, cabeçalhos do Raio-X e botões de janela precisam mostrar foco no tema escuro.

---

### Task 1: Helpers puros de layout, teclado e acessibilidade

**Files:**
- Modify: `cleanix/dialogs.py` (após `startup_content_limit`, linha ~107)
- Test: `tests/test_a11y.py` (criar)

**Interfaces:**
- Produces (todas em `cleanix.dialogs`):
  - `dialog_size_for_workarea(preferred_width: int, preferred_height: int, workarea_width: int, workarea_height: int) -> tuple[int, int]`
  - `detail_area_height(preferred: int, workarea_height: int) -> int`
  - `dialog_margin(workarea_height: int) -> int`
  - `workarea_from_geometry(width: int, height: int) -> tuple[int, int]`
  - `parse_screen_size(value: str) -> tuple[int, int] | None`
  - `safe_default_index(button_classes: list[list[str]]) -> int | None`
  - `is_close_key(keyval: int, state: Gdk.ModifierType) -> bool`
  - `a11y_label(widget, label: str, tooltip: bool = False) -> None`
  - `primary_workarea() -> tuple[int, int] | None`
  - `fit_dialog_to_monitor(window, width: int, height: int) -> tuple[int, int]`
  - `install_dialog_keys(window, buttons=None) -> None`
  - `adaptive_detail_height(preferred: int) -> int`
  - `current_dialog_margin() -> int`
- Constants: `COMPACT_HEIGHT = 700`, `DIALOG_MARGIN = 40`, `MIN_DIALOG_WIDTH = 480`, `MIN_DIALOG_HEIGHT = 360`, `WORKAREA_RESERVE = 80`.
- Nota: GTK4 não expõe `Gdk.Monitor.get_workarea()`; a área útil é aproximada pela geometria do monitor menos `WORKAREA_RESERVE` (barra superior + dock).

- [ ] **Step 1: Write the failing tests**

```python
import ast
import unittest
from pathlib import Path

import gi
gi.require_version('Gdk', '4.0')
from gi.repository import Gdk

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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_a11y -v`
Expected: FAIL com `AttributeError: module 'cleanix.dialogs' has no attribute 'dialog_size_for_workarea'`.

- [ ] **Step 3: Implement the helpers in `cleanix/dialogs.py`**

Regras exatas:
- `dialog_size_for_workarea`: valores `<= 0` passam intactos (`-1`); senão `min(preferido, max(MIN_*, workarea - DIALOG_MARGIN))`.
- `detail_area_height`: se `workarea_height < COMPACT_HEIGHT`, `max(120, preferred - 60)`; senão `preferred`.
- `dialog_margin`: `12` quando `workarea_height < COMPACT_HEIGHT`, senão `18`.
- `workarea_from_geometry`: `(width, max(MIN_DIALOG_HEIGHT, height - WORKAREA_RESERVE))`.
- `parse_screen_size`: aceita `"<largura>x<altura>"` com inteiros positivos; `None` caso contrário.
- `primary_workarea` consulta `CLEANIX_SCREEN_SIZE` antes do monitor real (override usado pelo harness de tela pequena).
- `safe_default_index`: primeiro índice cujas classes não incluam `btn-danger` nem `btn-green`; `None` se não houver.
- `is_close_key`: `Escape` ou `(CONTROL_MASK e tecla w/W)`.
- `a11y_label`: `widget.update_property([Gtk.AccessibleProperty.LABEL], [label])`; com `tooltip=True`, também `set_tooltip_text(label)`.
- `primary_workarea`: primeiro monitor de `Gdk.Display.get_default()`, retorna `workarea_from_geometry(*get_geometry())`; `None` sem display.
- `fit_dialog_to_monitor`: aplica `dialog_size_for_workarea` e chama `window.set_default_size(*tamanho)`.
- `install_dialog_keys`: `Gtk.EventControllerKey` com `key-pressed`; se `is_close_key`, `window.close()` e `True`; quando `buttons` for passado, usa `safe_default_index([b.get_css_classes() for b in buttons])` e `window.set_default_widget(buttons[i])`.
- `adaptive_detail_height` e `current_dialog_margin`: leem `primary_workarea()` e delegam às funções puras; sem display usam `COMPACT_HEIGHT` e `18` respectivamente.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_a11y -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/dialogs.py tests/test_a11y.py
git commit -m "feat(a11y): adiciona helpers de teclado, rótulos e tamanho"
```

---

### Task 2: Aplicar tamanho, Esc/Ctrl+W e default seguro em todos os diálogos

**Files:**
- Modify: `cleanix/dialogs.py`
- Test: `tests/test_a11y.py`

**Interfaces:**
- Consumes: `fit_dialog_to_monitor`, `install_dialog_keys`, `safe_default_index` (Task 1).

- [ ] **Step 1: Write the failing structural test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest tests.test_a11y.DialogKeyWiringTest -v`
Expected: FAIL listando `DetailsDialog`, `_ActionDialog`, `_PreviewCleanupDialog`, `AdjustmentsDialog`, `SettingsDialog`, `HistoryDialog`, `SmartHealthDialog`, `CompareSnapshotsDialog`, `XRayDialog`, `SpaceAnalysisDialog`.

- [ ] **Step 3: Wire the dialogs**

Para cada classe abaixo, trocar `set_default_size(...)` por `fit_dialog_to_monitor(self, w, h)` e chamar `install_dialog_keys(self, [...])` no fim do `__init__`, depois de criar os botões:

| Classe | Tamanho | Botões passados |
|---|---|---|
| `DetailsDialog` | 560, -1 | `[cancel, clean]` |
| `_ActionDialog` | 1080, -1 | `[close]` |
| `_PreviewCleanupDialog` | 560, 420 | `[close, self.refresh_btn, self.remove_btn]` |
| `AdjustmentsDialog` | 560, -1 | `[close]` |
| `SettingsDialog` | 520, -1 | `[close]` |
| `HistoryDialog` | 520, -1 | `[clear, close]` |
| `SmartHealthDialog` | 620, 420 | `[close, self.install_btn, self.check_btn]` |
| `CompareSnapshotsDialog` | 720, 520 | `[close]` |
| `XRayDialog` | 760, 620 | `[close, self.footer_refresh_btn, self.export_json_btn, self.export_csv_btn, self.export_btn]` |
| `SpaceAnalysisDialog` | 760, 560 | `[self.scan_btn, self.cancel_btn, self.trash_btn, close]` |

No diálogo interno de exclusões (`_manage_excludes`) e no de escolha de pasta, trocar `set_default_size` por `fit_dialog_to_monitor(dialog, ...)` e instalar teclas com o botão de fechar.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_a11y tests.test_dialogs -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/dialogs.py tests/test_a11y.py
git commit -m "feat(a11y): adiciona Esc/Ctrl+W e tamanho responsivo aos diálogos"
```

---

### Task 3: Rótulos acessíveis, foco visível e i18n

**Files:**
- Modify: `cleanix/cleanixwindow.py`
- Modify: `cleanix/dialogs.py`
- Modify: `cleanix/styles.css`
- Modify: `cleanix/locale/pt_BR.json`, `cleanix/locale/en.json`, `cleanix/locale/es.json`
- Test: `tests/test_a11y.py`

- [ ] **Step 1: Add the failing CSS/label tests**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_a11y.FocusCssTest tests.test_a11y.A11yKeysTest -v`
Expected: FAIL nos três seletores e nas chaves `a11y.*`.

- [ ] **Step 3: Add keys and apply labels**

Chaves (inserir no topo de cada catálogo, ordem alfabética):

| Chave | pt_BR | en | es |
|---|---|---|---|
| `a11y.minimize` | Minimizar janela | Minimize window | Minimizar ventana |
| `a11y.maximize` | Maximizar janela | Maximize window | Maximizar ventana |
| `a11y.close` | Fechar janela | Close window | Cerrar ventana |
| `a11y.expand` | Expandir {name} | Expand {name} | Expandir {name} |
| `a11y.collapse` | Recolher {name} | Collapse {name} | Contraer {name} |

Aplicar:
- `cleanixwindow._top_bar`: `dialogs.a11y_label` em `btn_min`, `btn_max`, `btn_close` (com `tooltip=True`).
- `cleanixwindow._side_item`: `dialogs.a11y_label(btn, name)`.
- `cleanixwindow._status_bar`: rótulo `status.settings` no botão de configurações.
- `dialogs._make_card`: `a11y_label(header, i18n.t('a11y.expand', name=title))`; em `_toggle_card`, atualizar para `a11y.collapse`/`a11y.expand` conforme o estado.
- `dialogs.XRayDialog`: `a11y_label` na busca global com `xray.search_all`; os quatro `TextView` recebem o título do cartão via novo parâmetro `label` de `_make_text_area(min_height, label)`.

Foco inicial de cada diálogo, no fim do `__init__` (depois de `install_dialog_keys`):
`DetailsDialog` → primeiro check habilitado; `SettingsDialog` → dropdown de idioma; `HistoryDialog`/`AdjustmentsDialog`/`CompareSnapshotsDialog` → botão Fechar; `SmartHealthDialog` → botão Verificar; `XRayDialog` → botão Atualizar; `SpaceAnalysisDialog` → botão Escanear; `_PreviewCleanupDialog` → botão Atualizar; `_ActionDialog` → botão Fechar.

Em `styles.css`, adicionar um bloco único:

```css
.side-item:focus-visible,
.win-btn:focus-visible,
.win-close:focus-visible,
.status-btn:focus-visible,
.link-btn:focus-visible,
.xray-card-header:focus-visible,
.btn-secondary:focus-visible,
.btn-danger:focus-visible,
.btn-green:focus-visible {
    outline: 2px solid #3295F5;
    outline-offset: 2px;
}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_a11y tests.test_i18n -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/cleanixwindow.py cleanix/dialogs.py cleanix/styles.css \
        cleanix/locale/pt_BR.json cleanix/locale/en.json cleanix/locale/es.json \
        tests/test_a11y.py
git commit -m "feat(a11y): adiciona rótulos acessíveis e foco visível"
```

---

### Task 4: Responsividade do Raio-X

**Files:**
- Modify: `cleanix/dialogs.py` (`XRayDialog`)
- Test: `tests/test_a11y.py`

- [ ] **Step 1: Write the failing structure test**

```python
class XRayResponsiveTest(unittest.TestCase):
    def test_xray_actions_use_wrapping_flowbox(self):
        import inspect
        source = inspect.getsource(dialogs.XRayDialog)
        self.assertGreaterEqual(source.count('Gtk.FlowBox()'), 2)
        self.assertIn('adaptive_detail_height', source)
        self.assertIn('current_dialog_margin', source)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest tests.test_a11y.XRayResponsiveTest -v`
Expected: FAIL.

- [ ] **Step 3: Convert toolbar/footer and density**

- Trocar `actions = _hbox(8)` (barra de Expandir/Recolher/Copiar/Snapshot/Comparar) por `Gtk.FlowBox` com `selection_mode=NONE`, `max_children_per_line=5`, `min_children_per_line=1`, `column_spacing=8`, `row_spacing=8`, `halign=FILL`; usar `insert(btn, -1)`.
- Trocar o `footer = _hbox(10)` (Fechar/Atualizar/privacidade/JSON/CSV/HTML) por `Gtk.FlowBox` com os mesmos parâmetros e `max_children_per_line=5`; remover o `spacer`.
- Margens do `root`: `margin = current_dialog_margin()` para os quatro lados.
- Alturas: BIOS/Hardware `adaptive_detail_height(220)`, Rede/Sistema `adaptive_detail_height(160)`.

- [ ] **Step 4: Run tests and syntax check**

Run: `python3 -m unittest tests.test_a11y -v && python3 -m py_compile cleanix/dialogs.py`
Expected: PASS e sem erro de compilação.

- [ ] **Step 5: Commit**

```bash
git add cleanix/dialogs.py tests/test_a11y.py
git commit -m "feat(xray): quebra barras de ação e adapta densidade à tela"
```

---

### Task 5: Responsividade da Análise de espaço

**Files:**
- Modify: `cleanix/dialogs.py` (`SpaceAnalysisDialog`)
- Test: `tests/test_a11y.py`

- [ ] **Step 1: Write the failing structure test**

```python
class SpaceResponsiveTest(unittest.TestCase):
    def test_space_controls_wrap(self):
        import inspect
        source = inspect.getsource(dialogs.SpaceAnalysisDialog)
        self.assertIn('Gtk.FlowBox()', source)
        self.assertIn('current_dialog_margin', source)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest tests.test_a11y.SpaceResponsiveTest -v`
Expected: FAIL.

- [ ] **Step 3: Convert controls**

- `opts` (tamanho mínimo + excluir) vira `Gtk.FlowBox` (`max_children_per_line=2`, espaçamentos 8).
- `controls` (Escanear/Cancelar/Mover para Lixeira/Fechar) vira `Gtk.FlowBox` (`max_children_per_line=4`), removendo o `spacer`.
- Margens do `root`: `current_dialog_margin()`.
- Diálogo de exclusões: `fit_dialog_to_monitor` e `install_dialog_keys(dialog, [add, close])`.

- [ ] **Step 4: Run tests and syntax check**

Run: `python3 -m unittest tests.test_a11y -v && python3 -m py_compile cleanix/dialogs.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/dialogs.py tests/test_a11y.py
git commit -m "feat(space): quebra controles e adapta análise a telas pequenas"
```

---

### Task 6: Harness de tela pequena, documentação e verificação final

**Files:**
- Create: `tools/screenshot_dialog.py`
- Modify: `README.md`
- Modify: `docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md`

- [ ] **Step 1: Create the harness**

`tools/screenshot_dialog.py` recebe `--dialog {xray,space}` (obrigatório), `--size WxH` (padrão `1024x600`) e `--out` (padrão `/tmp/opencode/<dialog>-<size>.png`). Comportamento:
- define `os.environ['CLEANIX_SCREEN_SIZE'] = args.size` antes de criar os diálogos;
- cria `Gtk.Application`, `CleanixWindow`, aplica o tamanho pedido com `set_default_size` + `unmaximize`;
- instancia `dialogs.XRayDialog(win)` ou `dialogs.SpaceAnalysisDialog(win)` e chama `present()`;
- após 2500 ms, desenha o diálogo com `Gtk.WidgetPaintable` + `Gtk.Snapshot` + Cairo, como `tools/screenshot.py`;
- imprime `salvo <caminho> <largura>x<altura>` e encerra.

- [ ] **Step 2: Run the harness for both dialogs**

```bash
python3 tools/screenshot_dialog.py --dialog xray --size 1024x600 \
    --out /tmp/opencode/xray-1024.png
python3 tools/screenshot_dialog.py --dialog space --size 1024x600 \
    --out /tmp/opencode/space-1024.png
```
Expected: dois PNGs gerados; conferir visualmente que as barras quebraram e nada ficou cortado.

- [ ] **Step 3: Update README and roadmap**

- README: seção curta “Teclado e telas pequenas” — Esc/Ctrl+W fecham diálogos, Enter só age em ação segura, layout suporta 1024×600.
- Roadmap: marcar `[x]` em **1.3**, **2.2** (já entregue no lote 6) e **2.4**; atualizar “Estado salvo” com a nova contagem de testes e próximos passos (3.1, 3.2, 3.3, 2.3).

- [ ] **Step 4: Full verification**

```bash
python3 -m unittest discover -s tests
python3 tools/check_layout.py
python3 tools/check_language.py
python3 tools/screenshot.py --out /tmp/opencode/cleanix-final.png
```
Expected: todos os testes OK (201+), harnesses imprimem OK, PNGs gerados, `git status` limpo após o commit.

- [ ] **Step 5: Commit**

```bash
git add tools/screenshot_dialog.py README.md \
        docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md
git commit -m "docs: conclui acessibilidade e responsividade no roadmap"
```
