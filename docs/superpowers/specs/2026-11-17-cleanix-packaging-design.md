# Empacotamento Flatpak local — Desenho

**Item do roadmap:** 3.1 (empacotamento) — parte local, sem submissão ao Flathub.
**Data:** 2026-11-17

## Intenção

Deixar o Cleanix instalável e executável como Flatpak local, com metadados
AppStream válidos, `.desktop` correto dentro do sandbox e documentação de
build/release. O objetivo é provar que o pacote roda, não publicá-lo.

## Objetivos

- Manifesto Flatpak que constrói e instala com `flatpak-builder`.
- Wrapper `/app/bin/cleanix` que encontra o pacote Python.
- `.desktop` do Flatpak gerado da fonte local, com `Exec=cleanix` e sem
  `Path=@PROJECT_DIR@`.
- Metainfo com `<url>` e `<releases>`; validação por `appstreamcli`.
- `LICENSE` com o texto GPL-3.0, coerente com `GPL-3.0-or-later`.
- `install.sh` valida `.desktop` e metainfo quando as ferramentas existirem.
- Testes automatizados dos arquivos de empacotamento.
- README com comandos de build/instalação local e checklist do Flathub.

## Não-objetivos

- Submeter ao Flathub ou publicar releases.
- Adicionar screenshots (exigem hospedagem pública; ficam no checklist).
- Migrar para Meson/pyproject.
- Fazer ações administrativas (`pkexec`) funcionarem dentro do sandbox; a
  limitação será documentada.

## Restrições

- Sem dependências novas de runtime; PyYAML só nos testes, com `skip` se ausente.
- Não alterar limpeza, allowlist ou segurança.
- O app continua funcionando pelo método atual (`python3 -m cleanix.main`)
  fora do Flatpak.
- Runtime: `org.gnome.Platform//50` (GNOME 46 estava fora de suporte).

## Abordagens consideradas

- **A (escolhida):** corrigir manifesto, derivar `.desktop` da fonte local,
  completar metadados e cobrir com testes de empacotamento.
- **B:** apenas remendar o manifesto e documentar. Deixaria desktop/install e
  metadados sem verificação.
- **C:** migrar para Meson/pyproject. Padrão GNOME, mas adiciona um sistema de
  build inteiro para um app de script único; descartada.

## Decisões

- Pacote Python instalado em `/app/share/cleanix`; wrapper define
  `PYTHONPATH=/app/share` e executa `python3 -m cleanix.main`.
- `.desktop` do Flatpak é gerado com `sed` a partir de
  `data/br.cleanix.Cleanix.desktop`: troca `Exec` por `cleanix` e remove `Path=`.
- Manifesto usa `skip` para não copiar `.git`, docs, testes e capturas.
- `<releases>` recebe `0.1.0` na data deste desenho; a versão vem de
  `cleanix/__init__.py`.
- `LICENSE` é copiado de `/usr/share/common-licenses/GPL-3`.
- Build real: instalar `flatpak-builder` via apt e `org.gnome.Sdk//50` via
  Flathub; validar com `flatpak-builder --user --install` e um teste de import
  dentro do sandbox.

## Entregável de verificação

`python3 -m unittest discover -s tests`, `appstreamcli validate --no-net`,
`desktop-file-validate` e build/instalação Flatpak concluídos com sucesso.
