# Empacotamento Flatpak local — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tornar o Cleanix instalável e executável como Flatpak local, com metadados AppStream válidos, `.desktop` correto no sandbox, licença e verificação de build.

**Architecture:** O pacote Python vai para `/app/share/cleanix`; um launcher em `/app/bin/cleanix` define `PYTHONPATH=/app/share` e executa `python3 -m cleanix.main`. O `.desktop` do Flatpak é gerado da fonte local por `flatpak/make-desktop.sh`, removendo `Path=` e trocando `Exec` por `cleanix`. Testes de empacotamento validam XML, YAML, scripts e ferramentas externas.

**Tech Stack:** Python 3.10+, GTK4/PyGObject, unittest, PyYAML (testes, opcional), flatpak-builder, AppStream CLI.

**Spec:** `docs/superpowers/specs/2026-11-17-cleanix-packaging-design.md`

## Global Constraints

- Sem dependências novas de runtime; PyYAML só nos testes, com `skip` se ausente.
- Não alterar limpeza, allowlist ou segurança.
- O método atual (`python3 -m cleanix.main`) continua funcionando fora do Flatpak.
- Runtime: `org.gnome.Platform//50`.
- Versão do projeto: `cleanix.version` = `0.1.0`.
- App ID: `br.cleanix.Cleanix` em manifesto, metainfo, `.desktop` e `Gtk.Application`.
- Verificação final: `python3 -m unittest discover -s tests` verde.

## Review Focus

- **Sandbox sem `pkexec`/APT/SMART:** ações administrativas devem mostrar indisponibilidade, não derrubar o app; o Flatpak roda sem root.
- **`.desktop` gerado:** `Exec=cleanix` precisa existir em `/app/bin` e `Path=@PROJECT_DIR@` não pode sobrar dentro do sandbox.
- **Metainfo coerente:** `id`, `launchable`, ícone e `provides/binary` apontam para o mesmo app-id/comando.
- **Build reprodutível:** a fonte `dir` não pode copiar `.git`, testes, docs, capturas nem `build-dir`.
- **Home do usuário:** limpeza e análise enxergam apenas o que os `finish-args` permitem; nada fora do home deve ser tocado.

---

### Task 1: Metadados AppStream e licença

**Files:**
- Modify: `data/br.cleanix.Cleanix.metainfo.xml`
- Create: `LICENSE`
- Test: `tests/test_packaging.py` (criar)

**Interfaces:**
- Consumes: `cleanix.version` (`0.1.0`).
- Produces: metainfo com `<url type="homepage">` e `<releases><release version="0.1.0" date="2026-11-17"/></releases>`; `LICENSE` com GPL-3.0.

- [ ] **Step 1: Write the failing tests**

```python
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import cleanix

ROOT = Path(__file__).resolve().parents[1]
METAINFO = ROOT / 'data' / 'br.cleanix.Cleanix.metainfo.xml'
APP_ID = 'br.cleanix.Cleanix'
HOMEPAGE = 'https://github.com/viniciuswerneck/Cleanix'


class MetainfoTest(unittest.TestCase):
    def setUp(self):
        self.root = ET.parse(METAINFO).getroot()

    def test_release_matches_project_version(self):
        releases = self.root.findall('releases/release')
        self.assertTrue(releases)
        self.assertEqual(releases[0].get('version'), cleanix.version)
        self.assertEqual(releases[0].get('date'), '2026-11-17')

    def test_homepage_url(self):
        urls = {node.get('type'): node.text
                for node in self.root.findall('url')}
        self.assertEqual(urls.get('homepage'), HOMEPAGE)

    def test_launchable_and_binary_match_app_id(self):
        self.assertEqual(self.root.findtext('launchable'),
                         f'{APP_ID}.desktop')
        self.assertEqual(self.root.findtext('provides/binary'), 'cleanix')

    @unittest.skipUnless(shutil.which('appstreamcli'), 'appstreamcli ausente')
    def test_metainfo_validates(self):
        result = subprocess.run(
            ['appstreamcli', 'validate', '--no-net', str(METAINFO)],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class LicenseTest(unittest.TestCase):
    def test_license_matches_declared_project_license(self):
        license_file = ROOT / 'LICENSE'
        self.assertTrue(license_file.exists())
        text = license_file.read_text(encoding='utf-8')
        self.assertIn('GNU GENERAL PUBLIC LICENSE', text)
        self.assertIn('Version 3', text)
        root = ET.parse(METAINFO).getroot()
        self.assertEqual(root.findtext('project_license'),
                         'GPL-3.0-or-later')
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_packaging -v`
Expected: FAIL em `releases`, `homepage`, `LICENSE` e validação AppStream.

- [ ] **Step 3: Implement the metainfo and license**

Adicione em `data/br.cleanix.Cleanix.metainfo.xml`, antes de `<launchable>`:

```xml
  <url type="homepage">https://github.com/viniciuswerneck/Cleanix</url>
```

E antes do fechamento `</component>`:

```xml
  <releases>
    <release version="0.1.0" date="2026-11-17"/>
  </releases>
```

Copie a licença local:

```bash
cp /usr/share/common-licenses/GPL-3 LICENSE
```

Se o caminho não existir, gere com `curl -fsSL https://www.gnu.org/licenses/gpl-3.0.txt -o LICENSE`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_packaging -v`
Expected: PASS (se o `appstreamcli` ainda emitir aviso, registre um `Ruling:` no ledger e ajuste o teste para exigir ausência de linhas `E:`).

- [ ] **Step 5: Commit**

```bash
git add data/br.cleanix.Cleanix.metainfo.xml LICENSE tests/test_packaging.py
git commit -m "feat(packaging): completa metadados AppStream e licença"
```

---

### Task 2: Instalação local instala e valida metadados

**Files:**
- Modify: `install.sh`
- Test: `tests/test_packaging.py`

**Interfaces:**
- Consumes: `data/br.cleanix.Cleanix.metainfo.xml` e `desktop-file-validate`/`appstreamcli` opcionais.
- Produces: instalação em `${XDG_DATA_HOME:-$HOME/.local/share}/metainfo/br.cleanix.Cleanix.metainfo.xml`; `.desktop` instalado sem `@PROJECT_DIR@`.

- [ ] **Step 1: Write the failing tests**

```python
class InstallScriptTest(unittest.TestCase):
    def test_installs_metainfo_and_substitutes_project_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, XDG_DATA_HOME=tmp)
            result = subprocess.run(
                ['bash', str(ROOT / 'install.sh')],
                capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            apps = Path(tmp) / 'applications' / f'{APP_ID}.desktop'
            metainfo = Path(tmp) / 'metainfo' / f'{APP_ID}.metainfo.xml'
            self.assertTrue(metainfo.exists())
            text = apps.read_text(encoding='utf-8')
            self.assertNotIn('@PROJECT_DIR@', text)
            self.assertIn(f'Path={ROOT}', text)

    def test_validates_metadata_when_tools_exist(self):
        script = (ROOT / 'install.sh').read_text(encoding='utf-8')
        self.assertIn('desktop-file-validate', script)
        self.assertIn('appstreamcli validate', script)
```

Adicione os imports `os` e `tempfile` no topo do teste.

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest tests.test_packaging.InstallScriptTest -v`
Expected: FAIL porque o metainfo não é instalado e o script não valida AppStream.

- [ ] **Step 3: Implement the install script changes**

Em `install.sh`, adicione:

```bash
METAINFO_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/metainfo"
```

Inclua `"$METAINFO_DIR"` no `mkdir -p`, instale o metainfo:

```bash
install -m 644 "$PROJECT_DIR/data/$APP_ID.metainfo.xml" \
    "$METAINFO_DIR/$APP_ID.metainfo.xml"
```

E valide, mantendo o padrão condicional já usado:

```bash
command -v appstreamcli >/dev/null && \
    appstreamcli validate --no-net "$METAINFO_DIR/$APP_ID.metainfo.xml" || true
```

Atualize a mensagem final com o caminho do metainfo.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest tests.test_packaging.InstallScriptTest -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add install.sh tests/test_packaging.py
git commit -m "feat(packaging): instala e valida metadados no install.sh"
```

---

### Task 3: Launcher, desktop derivado e manifesto Flatpak

**Files:**
- Create: `flatpak/launcher.sh`
- Create: `flatpak/make-desktop.sh`
- Modify: `flatpak/br.cleanix.Cleanix.yml`
- Test: `tests/test_packaging.py`

**Interfaces:**
- Consumes: `data/br.cleanix.Cleanix.desktop`, `cleanix/main.py`.
- Produces: `/app/bin/cleanix` (launcher) e `.desktop` Flatpak com `Exec=cleanix` e sem `Path=`.

- [ ] **Step 1: Write the failing tests**

```python
try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


class FlatpakManifestTest(unittest.TestCase):
    @unittest.skipUnless(yaml, 'PyYAML ausente')
    def test_manifest_contract(self):
        manifest = yaml.safe_load(
            (ROOT / 'flatpak' / 'br.cleanix.Cleanix.yml').read_text(
                encoding='utf-8'))
        self.assertEqual(manifest['app-id'], APP_ID)
        self.assertEqual(manifest['runtime'], 'org.gnome.Platform')
        self.assertEqual(str(manifest['runtime-version']), '50')
        self.assertEqual(manifest['command'], 'cleanix')
        self.assertNotIn('|| true', json.dumps(manifest))
        module = manifest['modules'][0]
        commands = '\n'.join(module['build-commands'])
        self.assertIn('PYTHONPATH=/app/share', commands)
        self.assertIn('launcher.sh', commands)
        self.assertIn('make-desktop.sh', commands)
        self.assertIn('skip', module['sources'][0])
        for skipped in ('.git', 'tests', 'docs', 'build-dir'):
            self.assertIn(skipped, module['sources'][0]['skip'])

    def test_launcher_sets_pythonpath_and_runs_module(self):
        text = (ROOT / 'flatpak' / 'launcher.sh').read_text(encoding='utf-8')
        self.assertIn('PYTHONPATH=/app/share', text)
        self.assertIn('python3 -m cleanix.main', text)

    def test_generated_desktop_is_valid(self):
        generated = ROOT / 'flatpak' / 'make-desktop.sh'
        self.assertTrue(generated.exists())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / f'{APP_ID}.desktop'
            subprocess.run(
                ['bash', str(generated),
                 str(ROOT / 'data' / 'br.cleanix.Cleanix.desktop'), str(out)],
                check=True)
            text = out.read_text(encoding='utf-8')
            self.assertNotIn('@PROJECT_DIR@', text)
            self.assertIn('Exec=cleanix', text)
            self.assertNotIn('\nPath=', text)
            if shutil.which('desktop-file-validate'):
                result = subprocess.run(
                    ['desktop-file-validate', str(out)],
                    capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
```

Adicione `import json` no topo.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_packaging.FlatpakManifestTest -v`
Expected: FAIL porque os scripts e o manifesto novo não existem.

- [ ] **Step 3: Implement the launcher, desktop generator and manifest**

`flatpak/launcher.sh`:

```bash
#!/bin/sh
set -eu
export PYTHONPATH=/app/share${PYTHONPATH:+:$PYTHONPATH}
exec python3 -m cleanix.main "$@"
```

`flatpak/make-desktop.sh`:

```bash
#!/bin/sh
set -eu
src="$1"
dst="$2"
mkdir -p "$(dirname "$dst")"
sed -e 's|^Exec=.*|Exec=cleanix|' -e '/^Path=/d' "$src" > "$dst"
chmod 644 "$dst"
```

No manifesto, use runtime `'50'`, instale os scripts:

```yaml
      - install -Dm755 flatpak/launcher.sh /app/bin/cleanix
      - install -Dm644 flatpak/make-desktop.sh /app/share/cleanix/make-desktop.sh
      - bash flatpak/make-desktop.sh data/br.cleanix.Cleanix.desktop /app/share/applications/br.cleanix.Cleanix.desktop
```

Troque o `cp -a cleanix` por cópia limpa do pacote e remova `__pycache__`:

```yaml
      - install -d /app/share/cleanix
      - cp -a cleanix/. /app/share/cleanix/
      - find /app/share/cleanix -name __pycache__ -type d -prune -exec rm -rf {} +
```

Adicione `skip` à fonte `dir`:

```yaml
        skip:
          - .git
          - .superpowers
          - build-dir
          - .flatpak-builder
          - docs
          - tests
          - tools
          - 'preview_*.png'
          - mocup.png
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_packaging -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add flatpak/br.cleanix.Cleanix.yml flatpak/launcher.sh flatpak/make-desktop.sh tests/test_packaging.py
git commit -m "feat(packaging): corrige launcher e desktop do Flatpak"
```

---

### Task 4: Build real, documentação e fechamento do roadmap

**Files:**
- Modify: `README.md`
- Modify: `.gitignore`
- Modify: `docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md`

**Interfaces:**
- Consumes: todas as entregas das Tasks 1–3.
- Produces: Flatpak instalado localmente e comandos documentados.

- [ ] **Step 1: Install build tooling**

Run: `sudo -n apt-get install -y flatpak-builder`
Expected: pacote instalado. Se `sudo -n` falhar por senha, peça ao usuário para rodar o comando e pare aqui.

- [ ] **Step 2: Install the GNOME SDK**

Run: `flatpak install --user -y flathub org.gnome.Sdk//50`
Expected: SDK 50 instalado (download grande).

- [ ] **Step 3: Build and install the Flatpak**

Run: `flatpak-builder --user --install --force-clean build-dir flatpak/br.cleanix.Cleanix.yml`
Expected: build concluído sem erro; app `br.cleanix.Cleanix` instalado.

- [ ] **Step 4: Verify the package inside the sandbox**

Run:

```bash
flatpak run --command=sh br.cleanix.Cleanix -c \
  'PYTHONPATH=/app/share python3 -c "import cleanix; print(cleanix.version)"'
```

Expected: `0.1.0`.

Run:

```bash
timeout 10 flatpak run br.cleanix.Cleanix 2>&1 | tee /tmp/opencode/flatpak-smoke.log
```

Expected: sem `Traceback` no log; encerramento por timeout é aceitável.

- [ ] **Step 5: Update README, .gitignore and roadmap**

No `README.md`, adicione uma seção **“Flatpak (local)”** com:

```bash
flatpak install --user -y flathub org.gnome.Sdk//50
flatpak-builder --user --install --force-clean build-dir \
    flatpak/br.cleanix.Cleanix.yml
flatpak run br.cleanix.Cleanix
```

Documente a limitação: dentro do sandbox as ações que usam `pkexec`/APT/SMART
podem ficar indisponíveis, e o acesso é limitado ao home e aos caminhos dos
`finish-args`. Liste o que falta para o Flathub (screenshots hospedadas e
submissão).

No `.gitignore`, adicione `build-dir/` e `.flatpak-builder/`.

No roadmap, marque **3.1** como `[x]` com a nota de que o build local foi
validado e que a publicação no Flathub (screenshots/submissão) segue como
passo futuro; atualize “Estado salvo” com a contagem de testes.

- [ ] **Step 6: Run the full verification**

Run: `python3 -m unittest discover -s tests`
Expected: todos os testes OK.

Run: `appstreamcli validate --no-net data/br.cleanix.Cleanix.metainfo.xml`
Expected: sem erros.

Run: `git status --short`
Expected: apenas os arquivos desta tarefa.

- [ ] **Step 7: Commit**

```bash
git add README.md .gitignore \
    docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md
git commit -m "docs: valida Flatpak local e conclui empacotamento no roadmap"
```
