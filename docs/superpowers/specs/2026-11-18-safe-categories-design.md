# Categorias seguras adicionais (2.3) — Desenho

**Item do roadmap:** 2.3 — cobertura segura adicional (categorias/ações de baixo risco, com prévia).
**Data:** 2026-11-18

## Intenção

Ampliar a limpeza com caches recriáveis do usuário, mantendo o modelo de segurança
existente: allowlist de raízes, sem seguir symlinks, sem apagar pastas-raiz, com
varredura/prévia (tamanho e arquivos) e confirmação explícita antes de remover.

## Categorias adicionadas

Todas `kind="cache"`, sem privilégios de administrador, sob `$HOME/.cache`:

| Chave | Nome (pt_BR) | Raízes |
|---|---|---|
| `fontconfig` | Cache de fontes | `~/.cache/fontconfig` |
| `mesa_shader` | Cache de shaders | `~/.cache/mesa_shader_cache`, `~/.cache/mesa_shader_cache_db` |
| `pip_cache` | Cache do pip | `~/.cache/pip` |

## Escopo de mudanças

- `cleanix/scanner.py`: incluir as categorias em `build_categories()`/`CATEGORIES`.
- `cleanix/dialogs.py`: ícones em `CATEGORY_ICONS`.
- `cleanix/locale/{pt_BR,en,es}.json`: chaves `category.fontconfig`, `category.mesa_shader`, `category.pip_cache`.
- `tests/test_scanner.py`: presença/atributos das categorias e limpeza de conteúdo preservando a raiz.
- `README.md`: listar as novas categorias em “O que é seguro limpar” / recursos.

## Não-objetivos

- Nenhuma ação administrativa nova, nenhuma limpeza automática, nenhuma categoria
  fora de `$HOME/.cache` ou sem allowlist explícita.
- Não alterar regras de seleção/confirmação: as categorias seguem o fluxo de
  prévia e confirmação já existente.