# Redesign visual (direção B) — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aplicar o visual "CCleaner refinado" ao app inteiro (paleta central, CSS novo, ícones SVG próprios no lugar de emojis) e reorganizar a tela inicial.

**Architecture:** `cleanix/theme.py` concentra as cores; `styles.css` declara as mesmas cores com `@define-color` e um teste garante a sincronia. `cleanix/icons.py` carrega SVGs Lucide de `cleanix/icons/` trocando `currentColor` pela cor do tom e entrega `Gtk.Image`s. A tela inicial ganha uma grade que empilha em uma coluna abaixo de 1100 px (`cleanix/layout.py`).

**Tech Stack:** Python 3.10+, GTK 4 (PyGObject), GdkPixbuf (loader SVG), Cairo, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-01-visual-refresh-design.md`

## Global Constraints

- Sem libadwaita; sem tema claro; sem mudar funcionalidades, fluxos ou regras de prévia/confirmação.
- Relatórios exportados ficam de fora: `xray.build_report_html` e `xray.build_support_summary` (e exports JSON/CSV) não mudam.
- Saem pictogramas emoji e símbolos usados **sozinhos como ícone de widget**; ficam símbolos tipográficos **dentro de textos** (`→ • ● ▲ ▼`, `⚠`/`✓`/`!`/`×` em frases ou listas).
- Textos novos entram nas três línguas (`cleanix/locale/pt_BR.json`, `en.json`, `es.json`) com as mesmas chaves.
- Acessibilidade preservada: foco visível, nomes acessíveis (`dialogs.a11y_label`), Enter seguro, layout em 1024×600.
- Capturas sempre fora da tela: `env -u WAYLAND_DISPLAY GDK_BACKEND=x11 xvfb-run -a -s "-screen 0 1600x1000x24" python3 tools/…`. Nunca abrir o app na tela real.
- Commits em pt-BR no estilo do repo (`feat(ui): …`), terminando com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Sem push.
- Ao final: `python3 -m unittest discover -s tests` verde; `tools/check_layout.py` e `tools/check_language.py` passam (rodando sob xvfb).

**Decisão do plano (desvio consciente do spec):** o spec previa ícones simbólicos via `Gtk.IconTheme`. O recolorimento simbólico do GTK aplica `fill`, o que preenche ícones de traço como os do Lucide. Por isso os ícones são renderizados por `GdkPixbuf` com `currentColor` trocado pela cor do tom (cor vem de `theme.py`, não do CSS). O resultado visual é o mesmo e é determinístico no Flatpak.

## Review Focus

1. Troca de idioma em Configurações (`_apply_language` reconstrói a UI): a tela nova precisa se reconstruir sem traceback e sem perder dados (métricas, categorias, histórico).
2. Janela em 1024×600: grade da Início empilha em uma coluna, nada corta horizontalmente.
3. Escala HiDPI (fator 2): ícones nítidos, não borrados.
4. Varredura ainda em curso: métricas mostram "Carregando…" e o botão principal mostra "Revisar e limpar" sem tamanho; nenhuma célula com "—" solto no topo.
5. Nome de ícone inexistente: falha alta nos testes, nunca um ícone vazio silencioso em produção (fallback para `circle-help` com log).

---

### Task 1: Paleta central e CSS base

**Files:**
- Create: `cleanix/theme.py`
- Modify: `cleanix/styles.css` (reescrita completa), `cleanix/charts.py`, `cleanix/cleanixwindow.py` (constantes `CATEGORY_COLORS`, `HEALTH_TEXTS` e cores em `<span foreground=…>`), `cleanix/dialogs.py` (cores literais em markup)
- Test: `tests/test_theme.py`

**Interfaces:**
- Produces: `theme.COLORS: dict[str, str]` (nome → `#rrggbb`), `theme.TONES: dict[str, str]` (tom → cor), `theme.CATEGORY_COLORS: tuple[str, ...]` (8 cores), `theme.HEALTH: dict[str, tuple[str, str, str]]` (`'ok'|'warn'|'bad'` → (glow, ring, bright)), `theme.hex_rgb(h: str) -> tuple[float, float, float]` (movida de `charts.py`, que reexporta).

Valores (do mockup B):

| nome | cor | | nome | cor |
|---|---|---|---|---|
| `bg` | `#12151c` | | `orange` | `#ff7a2f` |
| `sidebar` | `#0d1016` | | `orange_light` | `#ffb37f` |
| `card_top` | `#1b202b` | | `green` | `#2ad07a` |
| `card_bottom` | `#171b24` | | `green_dark` | `#1fae62` |
| `surface` | `#222836` | | `blue` | `#4da3ff` |
| `track` | `#262b36` | | `purple` | `#b278ff` |
| `text` | `#e9edf5` | | `amber` | `#f5b13d` |
| `text_muted` | `#9aa3b5` | | `red` | `#ff5d5d` |

`TONES`: `orange, green, blue, purple, amber, red` → as cores acima; `neutral` → `text_muted`; `on` → `text`; `active` → `orange_light`. `CATEGORY_COLORS`: blue, green, orange, purple, amber, red, `#3be0c0`, `#ff5f9e`.

- [ ] **Step 1: Write the failing tests** em `tests/test_theme.py`:
  - `test_css_defines_every_color`: lê `cleanix/styles.css`, extrai `@define-color (\w+) (#[0-9a-fA-F]{6});` e faz `assertEqual(css, theme.COLORS)`.
  - `test_no_literal_hex_outside_define_color`: nenhuma linha de `styles.css` fora das `@define-color` contém `#[0-9a-fA-F]{3,8}\b` (usar `@nome`, `alpha(@nome, x)` ou `rgba()` para branco/preto translúcido).
  - `test_no_literal_hex_in_ui_python`: em `cleanixwindow.py`, `charts.py` e `dialogs.py`, nenhum literal `'#[0-9a-fA-F]{6}'`.
  - `test_category_colors_cover_categories`: `len(theme.CATEGORY_COLORS) >= len(scanner.build_categories())`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_theme -v` → FAIL (`No module named cleanix.theme`).
- [ ] **Step 3: Implement** `theme.py` com os valores acima; trocar todos os literais de cor em `charts.py`, `cleanixwindow.py` e `dialogs.py` por `theme.…`.
- [ ] **Step 4: Rewrite `styles.css`** com bloco `@define-color` no topo e a direção B, mantendo **todos os nomes de classe já usados** no Python (`grep -o "add_css_class('[^']*')"` dá a lista). Pontos obrigatórios:
  - `window` fundo `@bg`; `.sidebar` fundo `@sidebar`; `.topbar` fundo `@sidebar`.
  - `.card`: `background-image: linear-gradient(to bottom, @card_top, @card_bottom)`, `border: 1px solid rgba(255,255,255,0.06)`, `border-radius: 14px`, padding 16px.
  - `.side-item.side-active`: `background-image: linear-gradient(to right, alpha(@orange, 0.22), alpha(@orange, 0))`, `box-shadow: inset 3px 0 0 @orange`, título em `@orange_light` (substitui o bloco sólido).
  - `.btn-green`: degradê `@green → @green_dark`, texto `#04140b` via `@define-color on_green`, `box-shadow: 0 6px 18px alpha(@green, 0.25)`, raio 10px.
  - `.btn-secondary`, `.status-btn`, `button` genérico de diálogo: fundo `rgba(255,255,255,0.05)`, borda `rgba(255,255,255,0.08)`, raio 10px, padding 8px 14px (menos grossos que hoje).
  - Widgets genéricos para diálogos: `notebook`, `notebook > header`, `notebook > header tab`, `notebook > stack` com fundo `@card_bottom` (corrige a área branca da Análise de espaço); `entry`, `dropdown`, `spinbutton`, `checkbutton`, `switch`, `scrollbar`, `columnview`/`listview`/`treeview` com fundo escuro e texto `@text`.
  - `.muted`, `.sub`, `.metric-label`, `.legend`: cor `@text_muted` (contraste ≥ 4.5:1 sobre `@card_bottom`).
  - Foco: manter `outline` azul visível (`@blue`) em `:focus-visible` como hoje.
- [ ] **Step 5: Run** `python3 -m unittest discover -s tests` → todos verdes.
- [ ] **Step 6: Capture** antes/depois: `tools/screenshot.py --out …/t1-home.png` e `tools/screenshot_dialog.py --dialog space --size 1024x600 --out …/t1-space.png` (comandos sob xvfb, ver Global Constraints). Conferir: área de abas não está mais branca; cartões com borda fina.
- [ ] **Step 7: Commit** `feat(ui): paleta central e CSS da direção B`.

### Task 2: Ícones SVG próprios

**Files:**
- Create: `cleanix/icons.py`, `cleanix/icons/*.svg`, `cleanix/icons/LICENSE.lucide`
- Test: `tests/test_icons.py`

**Interfaces:**
- Consumes: `theme.TONES`.
- Produces:
  - `icons.ICON_NAMES: frozenset[str]` (nomes disponíveis, = arquivos em `cleanix/icons/`).
  - `icons.svg_for(name: str, color: str) -> bytes` — SVG com `currentColor` trocado por `color`; nome desconhecido → `circle-help` + `logging.warning`.
  - `icons.image(name: str, tone: str = 'on', size: int = 18) -> Gtk.Image` — textura renderizada em `size * scale_factor` (atualiza em `notify::scale-factor`), `set_pixel_size(size)`, cache por `(name, color, px)`.
  - `icons.tile(name: str, tone: str, size: int = 17) -> Gtk.Box` — "pastilha": caixa com classes `icon-tile` e `tone-<tone>` contendo `image(name, tone, size)`.
  - `icons.button_content(name: str, label: str, tone: str = 'on') -> Gtk.Box` — ícone + `Gtk.Label` para usar com `button.set_child(...)`.
- CSS (adicionar em `styles.css`): `.icon-tile` 30×30, raio 9px; `.tone-<t>` com `background-color: alpha(@<cor>, 0.15)` para cada tom.

Ícones (nomes Lucide; arquivo `cleanix/icons/<nome>.svg`): `house, sparkles, gauge, sliders-horizontal, scan-search, folder-search, history, circle-help, settings, minus, square, x, monitor, circle-check, circle-alert, circle-x, hard-drive, memory-stick, cpu, trash-2, image, globe, folder-clock, type, gamepad-2, boxes, package, activity, clock, refresh-cw, chevron-right, chevron-down, lock, copy, heart-pulse, network, circuit-board, server, package-open, box, triangle-alert, check, folder, arrow-right`. Se algum não existir na versão baixada, escolher o equivalente mais próximo do Lucide e registrar no commit.

- [ ] **Step 1: Baixar o Lucide** (download autorizado pelo usuário ao aprovar este plano): em um diretório novo e vazio do scratchpad, `npm pack lucide-static@latest`, extrair, copiar só os SVGs da lista de `package/icons/` para `cleanix/icons/` e o `package/LICENSE` para `cleanix/icons/LICENSE.lucide` (anotar a versão na primeira linha do arquivo de licença). Não executar nada do pacote.
- [ ] **Step 2: Write the failing tests** em `tests/test_icons.py`:
  - `test_every_svg_uses_current_color`: cada `.svg` em `cleanix/icons/` contém `currentColor` e nenhum `#` de cor.
  - `test_svg_for_replaces_color`: `b'#2ad07a' in icons.svg_for('check', '#2ad07a')` e `b'currentColor' not in …`.
  - `test_unknown_name_falls_back`: `icons.svg_for('nao-existe', '#ffffff') == icons.svg_for('circle-help', '#ffffff')` e emite warning (`assertLogs`).
  - `test_image_renders_at_size`: `icons.image('house', 'orange', 24)` devolve `Gtk.Image` com `get_pixel_size() == 24` e paintable não nulo.
  - `test_used_names_exist`: varre `cleanix/*.py` por `icons\.(?:image|tile|button_content)\(\s*'([\w-]+)'` e por nomes em `CATEGORY_ICONS`; todos ∈ `icons.ICON_NAMES`.
  - `test_license_shipped`: `cleanix/icons/LICENSE.lucide` existe e menciona `ISC`.
- [ ] **Step 3: Run** `python3 -m unittest tests.test_icons -v` → FAIL.
- [ ] **Step 4: Implement** `icons.py` (loader: `GdkPixbuf.PixbufLoader.new_with_type('svg')`, `set_size(px, px)`, `write`, `close`, `Gdk.Texture.new_for_pixbuf`).
- [ ] **Step 5: Run** testes → PASS; `python3 -m unittest discover -s tests` verde.
- [ ] **Step 6: Commit** `feat(ui): ícones SVG próprios (Lucide, ISC)`.

### Task 3: Emojis → ícones na janela principal e nos diálogos

**Files:**
- Modify: `cleanix/cleanixwindow.py` (remover `emoji()` e `sidebar_icon()`), `cleanix/dialogs.py` (remover `_icon()`; `CATEGORY_ICONS` vira `dict[str, tuple[str, str]]`), `cleanix/styles.css` (remover classes mortas `app-logo`, `ubuntu-logo` etc.)
- Test: `tests/test_no_emoji.py`; atualizar testes existentes que leiam `get_label()` de botões que passam a ter filho.

**Interfaces:**
- Consumes: `icons.image`, `icons.tile`, `icons.button_content`.
- Produces: `dialogs.CATEGORY_ICONS: dict[str, tuple[str, str]]` (categoria → (ícone, tom)): trash→(`trash-2`, red), thumbnails→(`image`, purple), browsers→(`globe`, blue), tmp→(`folder-clock`, amber), fontconfig→(`type`, blue), mesa_shader→(`gamepad-2`, purple), pip_cache→(`boxes`, green), apt→(`package`, orange); fallback (`folder`, neutral).

Mapeamento (o que não está aqui segue o mesmo espírito):
- Topo: `🧹` → `icons.tile('sparkles', 'orange', 22)`; `– ▢ ✕` → `minus`, `square`, `x` (o fechar mantém a classe `win-close`).
- Menu: `go-home-symbolic`→`house`, `edit-clear`→`sparkles`, `utilities-system-monitor`→`gauge`, `emblem-system`→`sliders-horizontal`, `computer`→`scan-search`, `folder`→`folder-search`, `document-open`→`history`, `help-about`→`circle-help`; tom `neutral`, e `active` no item ativo. Logo da distro `⬤` → `icons.image('monitor', 'neutral', 28)`.
- Status: `✓` da barra → `circle-check` green; `⚙️` → `settings`. Saúde: `HEALTH_TEXTS` troca o caractere por ícone (`circle-check`/green, `circle-alert`/amber, `circle-x`/red); `_set_health` troca o ícone (novo `Gtk.Image` ou `set_from_paintable`).
- Diálogos: `💽`→`hard-drive`; `🖥️`→`monitor`; chips do Raio-X `🧩`→`circuit-board`, `⚙️`→`cpu`, `📦`→`package`, `🌐`→`network`, `🩺`→`heart-pulse`; programas `📦`/`🟠`/`🫐` → `package`/`package-open`/`box` (variante `teal` → tom `blue`); botões `🔒 …`→`button_content('lock', …)`, `📋 …`→`copy`; alerta `⚠️ ` antes de `_alert_texts` → `triangle-alert` amber ao lado do rótulo; chevrons `▸/▾` → `chevron-right`/`chevron-down` (trocar a imagem em `XRayDialog._toggle_card`, que hoje faz `card['chevron'].set_text(...)`); `✓` do histórico (linha 1264) → `check` green.
- Ficam (texto): `'⚠ ' + smart.degraded` (linha ~1474) e `'▸ ' + xray.smart_known` (linha ~2215) dentro de texto de detalhes.

- [ ] **Step 1: Write the failing test** `tests/test_no_emoji.py`:
  - `test_ui_has_no_pictographic_emoji`: para `cleanixwindow.py`, `dialogs.py` e `xray.py`, analisar com `ast`; ignorar o corpo de `build_report_html` e `build_support_summary` em `xray.py`; em todos os literais de string restantes, falhar se houver caractere em `U+1F000–U+1FAFF`, `U+2B00–U+2BFF`, o seletor `U+FE0F`, ou um destes usados como ícone: `✕ ▢ ⬤ ▸ ▾` quando o literal inteiro (sem espaços) for só o símbolo. Mensagem de falha com arquivo:linha.
  - `test_category_icons_are_named_icons`: todo valor de `CATEGORY_ICONS` é tupla `(nome, tom)` com nome ∈ `icons.ICON_NAMES` e tom ∈ `theme.TONES`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_no_emoji -v` → FAIL listando as ocorrências.
- [ ] **Step 3: Implement** a troca seguindo o mapeamento.
- [ ] **Step 4: Run** `python3 -m unittest discover -s tests` → verde (ajustar testes que leem `get_label()` para ler o rótulo filho).
- [ ] **Step 5: Capture** Raio-X e Análise de espaço (1024×600) e a Início; conferir ícones nítidos e alinhados, nenhum emoji visível.
- [ ] **Step 6: Commit** `feat(ui): troca emojis por ícones próprios`.

### Task 4: Grade responsiva

**Files:**
- Create: `cleanix/layout.py`
- Test: `tests/test_layout.py`

**Interfaces:**
- Produces:
  - `layout.BREAKPOINT = 1100`
  - `layout.layout_mode(width: int, breakpoint: int = BREAKPOINT) -> str` → `'wide'` se `width >= breakpoint`, senão `'narrow'`.
  - `class layout.ResponsiveRow(Gtk.Box)`: `__init__(spacing: int = 14, breakpoint: int = BREAKPOINT)`; `add(child: Gtk.Widget, weight: int = 1)`. Em `wide` fica horizontal e os filhos dividem a largura proporcional ao `weight` (`homogeneous=False`, `hexpand`, `set_size_request` mínimo por peso); em `narrow` fica vertical. A troca acontece em `do_size_allocate` chamando `layout_mode` e, se mudou, agenda `set_orientation` via `GLib.idle_add` (nunca muda orientação dentro do allocate).

- [ ] **Step 1: Write the failing tests:** `test_mode_wide_at_breakpoint` (`layout_mode(1100) == 'wide'`), `test_mode_narrow_below` (`layout_mode(1099) == 'narrow'`), `test_mode_small_screen` (`layout_mode(790) == 'narrow'`), `test_row_starts_horizontal` (`ResponsiveRow().get_orientation() == Gtk.Orientation.HORIZONTAL`), `test_apply_mode_switches` (método `apply_mode('narrow')` deixa vertical; `apply_mode('wide')` volta).
- [ ] **Step 2: Run** `python3 -m unittest tests.test_layout -v` → FAIL.
- [ ] **Step 3: Implement** `layout.py` (com `apply_mode(mode: str) -> None` público, usado pelo allocate e pelos testes).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(ui): linha responsiva para a tela inicial`.

### Task 5: Nova tela inicial

**Files:**
- Modify: `cleanix/cleanixwindow.py` (`_content`, blocos `_block_*`, `_metric`, `_refresh_system`, `_refresh_recoverable`, `_apply_language` se preciso), `cleanix/styles.css`, `cleanix/locale/{pt_BR,en,es}.json`, `tools/check_layout.py`
- Test: `tools/check_layout.py` (sob xvfb) + `tests/test_i18n.py` (já confere chaves iguais nos três catálogos)

**Interfaces:**
- Consumes: `layout.ResponsiveRow`, `icons.*`, `theme.*`.
- Preserva (outros códigos e `check_layout` dependem): `cleanup_review_btn`, `recoverable_label`, `recoverable_sub`, `cat_rows`, `cat_donut`, `metric_labels`/`metric_bars` com chaves `'disk'`, `'mem'`, `'cpu'`, `memory_release_btn`, `memory_panel_value`, `memory_panel_sub`, `memory_available_label`, `memory_cache_label`, `memory_chart`, `line_chart`, `cpu_now_label`, `disk_donut`, `disk_used_label`, `disk_free_label`, `disk_total_label`, `disks_refresh_btn`, `disks_list`, `history_btn`, `history_list`, `health_ring`, `health_title`, `last_check_label`, `health_icon`, `health_text`.

Chaves novas (pt_BR / en / es):

| chave | pt_BR | en | es |
|---|---|---|---|
| `cleanup.review_size` | `Revisar e limpar · {size}` | `Review and clean · {size}` | `Revisar y limpiar · {size}` |
| `cleanup.categories_title` | `Categorias de limpeza` | `Cleanup categories` | `Categorías de limpieza` |
| `perf.title` | `Desempenho ao vivo` | `Live performance` | `Rendimiento en vivo` |
| `storage.title` | `Armazenamento` | `Storage` | `Almacenamiento` |
| `metric.loading` | `Carregando…` | `Loading…` | `Cargando…` |
| `shortcut.cleanup.desc` | `Caches, temporários e lixeira` | `Caches, temp files and trash` | `Cachés, temporales y papelera` |
| `shortcut.optimize.desc` | `APT, journal, fstrim e mais` | `APT, journal, fstrim and more` | `APT, journal, fstrim y más` |
| `shortcut.xray.desc` | `Tudo sobre a sua máquina` | `Everything about your machine` | `Todo sobre tu equipo` |

Estrutura de `_content` (cada item é `ResponsiveRow`, pesos entre parênteses):
1. Saúde (2) + Métricas (1). Saúde: anel, `health_title`, `last_check_label`, linha `health_icon`+`health_text`, e `cleanup_review_btn` (`btn-green`). Métricas: três linhas Disco (`hard-drive`, blue), Memória (`memory-stick`, purple), CPU (`cpu`, orange), cada uma com `icons.tile`, rótulo, valor grande, detalhe e barra de 6px na cor do tom; antes do primeiro dado, valor = `metric.loading` em `.muted`.
2. Atalhos (1/1/1): botões `.shortcut` com `tile` + título (`sidebar.cleanup`/`sidebar.optimize`/`sidebar.xray`) + `shortcut.*.desc` + `arrow-right`; chamam `_open_details`, `_open_optimizer`, `_open_xray`; `a11y_label` com o título.
3. Categorias de limpeza (3) + Desempenho ao vivo (2). Categorias: título `cleanup.categories_title`, `cleanup.recoverable` + `recoverable_label` + `recoverable_sub`, lista com `tile(CATEGORY_ICONS[k])`, nome e tamanho (`cat_rows`), e `cat_donut` colorido com `theme.CATEGORY_COLORS`. Desempenho: título `perf.title` (ícone `activity`), CPU (`line_chart` + `cpu_now_label`), memória (`memory_panel_*`, `memory_chart`, rótulos disponível/cache) e `memory_release_btn`.
4. Armazenamento (1, linha cheia): título `storage.title` (ícone `hard-drive`), `disk_donut` + legenda + total, depois `disks.section` + `disks_refresh_btn` + `disks_list` com mais respiro (linhas de partição recuadas e alinhadas em grade de 2 colunas: nome | detalhes).
5. Últimas ações (linha cheia): como hoje, cada item com `icons.image('circle-check', 'green')`, título, detalhe e data à direita.

Comportamento:
- `_refresh_recoverable`: total > 0 → `cleanup_review_btn.set_label(t('cleanup.review_size', size=format_bytes(total)))`; senão `t('cleanup.review')`.
- Títulos de cartão com classe `card-title` na ordem: `Categorias de limpeza`, `Desempenho ao vivo`, `Armazenamento`, `Últimas Ações` (pt_BR).

- [ ] **Step 1: Update `tools/check_layout.py`** (o teste que falha primeiro): `expected` = a lista de títulos acima; botão principal aceita `'Revisar e limpar'` **ou** começa com `'Revisar e limpar · '`; manter as checagens de `cpu_now`, categorias e ausência de checkboxes; trocar a checagem `'O que deseja fazer?'` por: existem 3 botões com classe `shortcut`; nenhuma métrica em `metric_labels` com texto `'—'`.
- [ ] **Step 2: Run** `env -u WAYLAND_DISPLAY GDK_BACKEND=x11 xvfb-run -a python3 tools/check_layout.py` → `FALHAS: ordem dos painéis…`.
- [ ] **Step 3: Add** as chaves nos três catálogos; `python3 -m unittest tests.test_i18n -v` → PASS.
- [ ] **Step 4: Implement** a nova `_content` e os blocos; CSS de `.shortcut` (fundo `rgba(255,255,255,0.035)`, borda `rgba(255,255,255,0.06)`, raio 12px, hover mais claro), `.metric-value` 22–30px bold.
- [ ] **Step 5: Run** `check_layout.py` sob xvfb → `OK`; `tools/check_language.py` sob xvfb → OK; `python3 -m unittest discover -s tests` → verde.
- [ ] **Step 6: Exercise review focus:** sob xvfb, abrir a janela, chamar `win._apply_language('en')` e depois `('pt_BR')` num script ad hoc (pode estender `check_layout.py` com essa etapa) → sem traceback e títulos traduzidos.
- [ ] **Step 7: Capture** Início em 1536×1000 (topo e fim) e em 1024×600 (`tools/screenshot.py --size 1024x600` — adicionar `--size` à ferramenta se não existir, nos moldes de `screenshot_dialog.py`); conferir empilhamento em uma coluna e ausência de corte horizontal. Repetir com `GDK_SCALE=2` uma captura para nitidez dos ícones.
- [ ] **Step 8: Commit** `feat(ui): nova tela inicial (direção B)`.

### Task 6: Acabamento dos diálogos e documentação

**Files:**
- Modify: `cleanix/styles.css`, `cleanix/dialogs.py` (só classes CSS/alinhamento, sem mudar layout), `tools/screenshot_dialog.py` (novos `--dialog`), `README.md`, `preview_topo.png`, `preview_inferior.png`, `docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md` (nota da rodada visual)

- [ ] **Step 1: Extend** `tools/screenshot_dialog.py` com `--dialog` para `details`, `optimizer`, `adjustments`, `settings`, `history`, `smart` (este só se puder abrir sem `smartctl`/pkexec; senão pular) além de `xray` e `space`.
- [ ] **Step 2: Capture** todos em 1024×600 e revisar contra o spec: sem área branca, botões proporcionais (padding 8px 14px), campos alinhados (Análise de espaço: rótulo e valor da pasta na mesma linha, dropdown escuro), texto secundário legível, chips do Raio-X em pastilhas.
- [ ] **Step 3: Fix** o que destoar só com CSS ou classes/alinhamentos (`set_valign`, `set_hexpand`), sem reorganizar layout.
- [ ] **Step 4: Run** `python3 -m unittest discover -s tests` e as duas ferramentas sob xvfb → verdes.
- [ ] **Step 5: Update** `preview_topo.png`/`preview_inferior.png` com capturas novas (topo e fim da Início, 1536×1000) e acrescentar ao README uma linha em "Recursos" sobre ícones Lucide (licença ISC em `cleanix/icons/LICENSE.lucide`).
- [ ] **Step 6: Commit** `feat(ui): acabamento visual dos diálogos` e `docs: atualiza prévias e README do redesign`.
