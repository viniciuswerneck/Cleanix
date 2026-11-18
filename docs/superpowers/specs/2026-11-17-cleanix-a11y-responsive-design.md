# Design curto — acessibilidade básica (2.4) e responsividade (1.3)

## Intenção
Fechar os itens 2.4 e 1.3 do roadmap: permitir uso confiável só com teclado,
dar nome acessível aos controles principais e fazer o Raio-X e os diálogos
caberem em telas pequenas (alvo mínimo **1024×600**).

## Escolhas já feitas
- **Escopo de teclado A**: Tab/Shift+Tab previsível, foco visível, Esc fecha
  qualquer diálogo, Enter aciona a ação principal quando ela é segura, nome
  acessível nos controles só-ícone.
- **Fora de escopo**: atalhos globais de seção (Ctrl+1…6, F5, Ctrl+Q),
  auditoria de leitor de tela com AT-SPI, redesenho visual, mudanças em
  limpeza/segurança.

## Acessibilidade (2.4)
1. **Helper único de teclado** (`dialogs.py`): instala Esc → fechar e Ctrl+W →
   fechar em toda `Gtk.Window` de diálogo. Nada de `Enter` disparando ação
   destrutiva: o botão principal só vira default quando é seguro (Fechar,
   Copiar, Cancelar); confirmações de exclusão/limpeza continuam exigindo
   foco explícito no botão.
2. **Foco visível**: regra CSS `:focus-visible` com contorno de 2 px na cor de
   destaque para os controles customizados que hoje perdem o anel padrão
   (`.side-item`, `.xray-card-header`, `.win-btn`, botões `btn-secondary`).
   O foco inicial de cada diálogo vai para o primeiro controle útil.
3. **Nomes acessíveis**:
   - botões de janela `– ▢ ✕` recebem rótulo localizado;
   - `Gtk.TextView` de detalhe recebe o título do cartão como rótulo;
   - controles só-ícone e cabeçalhos clicáveis recebem `tooltip` + rótulo
     acessível;
   - spinner e ícones decorativos ficam fora da ordem de foco.
4. **i18n**: novas chaves `a11y.*` nos três catálogos (pt-BR, en, es),
   mantendo paridade — teste de i18n já cobre chaves ausentes.

## Responsividade (1.3)
1. **Helper de tamanho** (`dialogs.py`): calcula o tamanho do diálogo a partir
   da geometria do monitor menos uma reserva fixa de 80 px (barra superior e
   dock), com margem de segurança — o GTK4 não expõe `get_workarea()`.
   Aplica-se a Raio-X, Análise de espaço, Configurações, Histórico, Saúde
   SMART, Comparar snapshots, Detalhes, Ação e Prévia de limpeza.
2. **Barras que quebram**: as barras de ações do Raio-X (topo e rodapé) e os
   controles da Análise de espaço passam a usar `Gtk.FlowBox` com espaçamento
   consistente, quebrando em duas linhas em 1024 px sem esconder nenhum botão.
3. **Densidade adaptativa**: altura mínima das áreas de detalhe do Raio-X
   encolhe em telas baixas (ex.: 220→160, 180→140) via helper testável;
   margens internas caem de 18 para 12 no modo compacto.
4. **Verificação visual**: harness offscreen captura Raio-X e Análise de
   espaço em 1024×600 para conferir que nada fica cortado ou inacessível.

## Como será testado
- `tests/test_a11y.py` e `tests/test_layout.py`: funções puras (tamanho de
  diálogo por workarea, altura de detalhe, decisão de ação default, lista de
  janelas que recebem Esc/Ctrl+W).
- Testes existentes: `python3 -m unittest discover -s tests` deve continuar
  verde (201+).
- Harnesses: `check_layout.py`, `check_language.py`, `screenshot.py` e nova
  captura em 1024×600.
- Verificação manual rápida: abrir cada diálogo, fechar com Esc, percorrer com
  Tab, confirmar foco visível.

## Riscos e mitigação
- **Enter acidental em ação destrutiva** → botão default só quando seguro;
  teste cobre a regra.
- **FlowBox mudar a ordem visual** → ordem declarada é a mesma; captura
  compara.
- **Diálogo ainda maior que a tela** → tamanho limitado ao workarea e conteúdo
  sempre dentro de `ScrolledWindow`.
- **Regressão de i18n** → paridade verificada pelo teste existente.

## O que fica para o plano
Ordem das tarefas, arquivos exatos, nomes das chaves novas e passos de
verificação/commit.
