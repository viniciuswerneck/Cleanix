# Plano de melhoria completo — Cleanix

> Execução incremental: implementar por fases (1 → 2 → 3), com testes/checks e commits.

## Fase 1
- [x] 1.1 Análise de espaço: progresso/etapas, contagem e resultado parcial ao cancelar
- [x] 1.2 Análise de espaço: exclusões de pastas e filtros (tamanho mínimo)
- [x] 1.3 Responsividade/consistência visual em telas densas (Otimização, Raio-X, Análise, diálogos) — barras de ação que quebram em várias linhas, margens compactas e áreas de detalhe adaptáveis; layout validado em 1024×600
- [x] 1.4 Mensagens/estados vazios e erros mais claros (ferramentas ausentes/indisponível, o que fazer)
- [x] 1.5 Documentação: “o que é seguro limpar” e troubleshooting no README/ajuda

## Fase 2
- [x] 2.1 Análise de espaço: mover para Lixeira com seleção, prévia e confirmação (duplicados: escolher cópia a manter)
- [x] 2.4 Acessibilidade básica: foco/teclado e rótulos nos controles principais — Esc/Ctrl+W fecham diálogos, Enter só ativa ação segura, foco visível e nomes acessíveis nos controles de ícone
- [x] 2.2 Lembretes: opção de notificação/agendamento do usuário (opt-in) sem limpeza automática
- [x] 2.3 Cobertura segura adicional (categorias/ações de baixo risco, com prévia) — cache de fontes, shaders Mesa e pip (caches do usuário em `~/.cache`, com prévia/confirmação)

## Fase 3
- [x] 3.1 Empacotamento: metadados AppStream, manifesto Flatpak, revisão desktop/install — build local validado (runtime GNOME 50, launcher/desktop corretos no sandbox, metainfo/licença validados). Publicação no Flathub (screenshots hospedadas e submissão) permanece como passo futuro
- [x] 3.2 Desempenho: ajustes na análise de espaço para pastas grandes — varredura em fluxo com heap/agregação online e pré-hash por prefixo em duplicados, contratos preservados
- [ ] 3.3 Qualidade: ampliar testes em bordas críticas

## Rodada visual (2026-12-01)
- [x] Redesign visual direção B ("CCleaner refinado"): paleta central, CSS novo, ícones Lucide no lugar de emojis, tela inicial reorganizada e responsiva, acabamento dos diálogos — spec `docs/superpowers/specs/2026-12-01-visual-refresh-design.md`, plano `docs/superpowers/plans/2026-12-01-visual-refresh.md`. Relatório HTML do Raio-X ficou de fora (rodada futura).

## Estado salvo (para continuar depois)
- **Branch:** `feat/funcionalidades-reais` (commits locais; sem push no último lote).
- **Última verificação:** `python3 -m unittest discover -s tests` → **273 testes OK** (2026-12-01).
- **Principais entregas recentes:** análise de espaço com progresso/resultado parcial, exclusões e filtro de tamanho, mover selecionados para Lixeira com prévia/confirmação e regra de manter cópia em duplicados; lembretes opt-in; acessibilidade básica (Esc/Ctrl+W, Enter seguro, foco visível e rótulos); responsividade de Raio-X, Análise de espaço e diálogos em telas de 1024×600; empacotamento Flatpak local validado (manifesto/runtime 50, metainfo/licença, build instalado); docs de limpeza segura/troubleshooting.
- **Arquivos-chave:** `cleanix/space.py`, `cleanix/dialogs.py` (`SpaceAnalysisDialog`, `XRayDialog` e helpers de layout/teclado), `tests/test_space.py`, `tests/test_a11y.py`, `tests/test_packaging.py`, `tools/screenshot_dialog.py`, `README.md`, `LICENSE`, `data/br.cleanix.Cleanix.metainfo.xml`, `flatpak/br.cleanix.Cleanix.yml`.
- **Próximos passos sugeridos:** **3.3** (ampliar testes em bordas críticas), conforme prioridade. Publicação no Flathub (screenshots/submissão) segue como passo futuro.
- **Lembrete:** manter princípios — nada apaga automaticamente; remoções só com seleção/prévia/confirmação; redigir identificadores por padrão nos exports/snapshots.
