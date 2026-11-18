# Categorias seguras adicionais (2.3) — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Adicionar categorias seguras de cache do usuário (fontes, shaders Mesa, pip) à limpeza, com prévia e confirmação pelo fluxo existente.

**Architecture:** As novas categorias são entradas adicionais em `scanner.build_categories()` (`kind="cache"`, sem admin) com raízes allowlisted em `$HOME/.cache`; ícones e nomes vêm de `dialogs.CATEGORY_ICONS` e `locale/*.json`, reaproveitando a varredura/limpeza e o diálogo de revisão atuais.

**Tech Stack:** Python 3.10+, GTK4/PyGObject (UI existente), unittest.

**Spec:** `docs/superpowers/specs/2026-11-18-safe-categories-design.md`

## Global Constraints

- Manter princípios de segurança: apenas raízes allowlisted, nunca seguir symlinks, nunca remover pastas-raiz, nada apagado sem seleção/prévia/confirmação.
- Novas categorias: `fontconfig` → `~/.cache/fontconfig`; `mesa_shader` → `~/.cache/mesa_shader_cache`, `~/.cache/mesa_shader_cache_db`; `pip_cache` → `~/.cache/pip` (todas `kind="cache"`, `requires_admin=False`).
- Chaves de locale `category.fontconfig`, `category.mesa_shader`, `category.pip_cache` presentes em `pt_BR`, `en`, `es`.
- Sem dependências novas.
- Verificação final: `python3 -m unittest discover -s tests` verde.

## Review Focus

- **Raízes estritas:** cada nova categoria aponta apenas para os diretórios allowlisted em `$HOME/.cache` e não amplia `is_within`/permissões.
- **Não remove raiz:** a limpeza apaga apenas conteúdo dentro das raízes (comportamento de `clean_category` para `kind="cache"`), preservando os diretórios-raiz.
- **Prévia/confirmação preservadas:** as categorias entram no scan/seleção como as demais, sem atalho que limpe automaticamente.
- **Ausência de raiz:** diretórios inexistentes não devem marcar a categoria como erro fatal (comportamento consistente com caches opcionais).

---

### Task 1: Categorias no scanner e testes de limpeza

**Files:**
- Modify: `cleanix/scanner.py`
- Test: `tests/test_scanner.py`

**Interfaces:**
- Consumes: `scanner.Category`, `scanner.build_categories`, `scanner.scan_category`, `scanner.clean_category`.
- Produces: `build_categories()` inclui `fontconfig`, `mesa_shader`, `pip_cache` com as raízes e atributos definidos.

- [ ] **Step 1: Write the failing tests**

Adicione em `tests/test_scanner.py`:

```python
class SafeCacheCategoriesTest(unittest.TestCase):
    def test_new_user_cache_categories_exist(self):
        cats = {cat.key: cat for cat in scanner.build_categories(Path.home())}
        for key in ('fontconfig', 'mesa_shader', 'pip_cache'):
            self.assertIn(key, cats)
            self.assertEqual(cats[key].kind, 'cache')
            self.assertFalse(cats[key].requires_admin)
        self.assertEqual(
            cats['fontconfig'].roots,
            (str(Path.home() / '.cache/fontconfig'),))
        self.assertEqual(
            cats['mesa_shader'].roots,
            (str(Path.home() / '.cache/mesa_shader_cache'),
             str(Path.home() / '.cache/mesa_shader_cache_db')))
        self.assertEqual(
            cats['pip_cache'].roots,
            (str(Path.home() / '.cache/pip'),))

    def test_clean_cache_category_keeps_root(self):
        with tempfile.TemporaryDirectory() as d:
            Path(os.path.join(d, 'a.bin')).write_bytes(b'x' * 10)
            os.makedirs(os.path.join(d, 'sub'))
            Path(os.path.join(d, 'sub', 'b.bin')).write_bytes(b'y' * 5)
            cat = scanner.Category(
                key='fontconfig', label='Cache de fontes',
                roots=(d,), kind='cache')
            r = scanner.clean_category(cat, open_set=set())
            self.assertEqual((r.files, r.bytes, r.errors), (2, 15, 0))
            self.assertTrue(os.path.isdir(d))
            self.assertEqual(os.listdir(d), [])

    def test_missing_cache_root_is_unavailable_not_error(self):
        with tempfile.TemporaryDirectory() as d:
            missing = os.path.join(d, 'nope')
            cat = scanner.Category(
                key='pip_cache', label='Cache do pip',
                roots=(missing,), kind='cache')
            r = scanner.scan_category(cat, open_set=set())
            self.assertFalse(r.available)
            self.assertEqual(r.errors, 0)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_scanner.SafeCacheCategoriesTest -v`
Expected: FAIL em `test_new_user_cache_categories_exist` (chaves ausentes); os outros podem passar por usarem categorias sintéticas.

- [ ] **Step 3: Implement the new categories**

Em `cleanix/scanner.py`, acrescente ao retorno de `build_categories()` (antes de fechar a tupla, após `apt` ou agrupado com caches do usuário — manter `apt` como categoria administrativa ao final se preferir, mas preserve a tupla existente e adicione as novas entradas):

```python
        Category(
            key="fontconfig",
            label="Cache de fontes",
            roots=(str(home / ".cache/fontconfig"),),
            kind="cache",
        ),
        Category(
            key="mesa_shader",
            label="Cache de shaders",
            roots=(
                str(home / ".cache/mesa_shader_cache"),
                str(home / ".cache/mesa_shader_cache_db"),
            ),
            kind="cache",
        ),
        Category(
            key="pip_cache",
            label="Cache do pip",
            roots=(str(home / ".cache/pip"),),
            kind="cache",
        ),
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_scanner -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/scanner.py tests/test_scanner.py
git commit -m "feat(cleaner): adiciona categorias seguras de cache do usuário"
```

---

### Task 2: Ícones e traduções

**Files:**
- Modify: `cleanix/dialogs.py`
- Modify: `cleanix/locale/pt_BR.json`
- Modify: `cleanix/locale/en.json`
- Modify: `cleanix/locale/es.json`

**Interfaces:**
- Consumes: chaves `category.fontconfig`, `category.mesa_shader`, `category.pip_cache`.
- Produces: `CATEGORY_ICONS` mapeia as novas chaves; catálogos contêm os nomes traduzidos.

- [ ] **Step 1: Write the failing test (i18n parity already covered)**

Execute a verificação de baseline dos catálogos (o teste de paridade existente deve falhar/alertar ao faltar chaves, mas para TDD explícito rode):

Run: `python3 -m unittest tests.test_i18n -v`
Expected: PASS hoje; após a mudança no scanner, `check_language.py`/uso em runtime exigirá as chaves — adicione primeiro as chaves e depois rode de novo (este passo vira verde na etapa 4).

- [ ] **Step 2: Update icons and locale strings**

Em `cleanix/dialogs.py`, adicione ao `CATEGORY_ICONS`:

```python
    'fontconfig': '🔤',
    'mesa_shader': '🎮',
    'pip_cache': '🐍',
```

Em `cleanix/locale/pt_BR.json` (junto às outras `category.*`):

```json
  "category.fontconfig": "Cache de fontes",
  "category.mesa_shader": "Cache de shaders",
  "category.pip_cache": "Cache do pip",
```

Em `cleanix/locale/en.json`:

```json
  "category.fontconfig": "Font Cache",
  "category.mesa_shader": "Shader Cache",
  "category.pip_cache": "pip Cache",
```

Em `cleanix/locale/es.json`:

```json
  "category.fontconfig": "Caché de fuentes",
  "category.mesa_shader": "Caché de shaders",
  "category.pip_cache": "Caché de pip",
```

- [ ] **Step 3: Run i18n/layout checks**

Run: `python3 tools/check_language.py`
Expected: `OK: ...` (sem chaves ausentes).

Run: `python3 -m unittest tests.test_i18n -v`
Expected: PASS.

- [ ] **Step 4: Run broader verification**

Run: `python3 -m unittest tests.test_scanner tests.test_i18n -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/dialogs.py cleanix/locale/pt_BR.json cleanix/locale/en.json cleanix/locale/es.json
git commit -m "feat(cleaner): adiciona nomes e ícones das novas categorias"
```

---

### Task 3: Documentação, roadmap e verificação final

**Files:**
- Modify: `README.md`
- Modify: `docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md`

**Interfaces:**
- Consumes: categorias implementadas nas Tasks 1–2.
- Produces: documentação alinhada e item 2.3 marcado como concluído.

- [ ] **Step 1: Update README**

Em `README.md`:
- Troque “Varredura segura de cinco categorias:” por “Varredura segura de oito categorias:” e inclua na lista:
  - cache de fontes (fontconfig);
  - cache de shaders (Mesa);
  - cache do pip.
- Em “O que é seguro limpar”, atualize o primeiro item para mencionar também “cache de fontes, shaders e do pip” como caches recriáveis do usuário.

- [ ] **Step 2: Run full verification**

Run: `python3 -m unittest discover -s tests`
Expected: todos os testes OK.

Run: `python3 tools/check_layout.py`
Expected: `OK...`

Run: `python3 tools/check_language.py`
Expected: `OK...`

- [ ] **Step 3: Update roadmap and close 2.3**

Em `docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md`:
- marque `2.3` como `[x]` com nota: cache de fontes, shaders Mesa e pip (caches do usuário em `~/.cache`, com prévia/confirmação);
- atualize “Última verificação” com a contagem de testes e “Próximos passos sugeridos” (remova 2.3, mantenha 3.3).

- [ ] **Step 4: Commit**

```bash
git add README.md docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md
git commit -m "docs: conclui categorias seguras adicionais no roadmap"
```
