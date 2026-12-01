# Redesign visual do Cleanix — desenho

**Data:** 2026-12-01
**Branch de partida:** `feat/funcionalidades-reais`

## Intenção

O usuário tentou seguir o visual do CCleaner (`mocup.png`), mas o resultado
ficou "estranho, meio bruto". Ele quer uma interface mais atraente, moderna e
bonita **sem perder a identidade CCleaner**: tema escuro, destaque laranja,
painel denso de informações.

Diagnóstico do estado atual (capturas em xvfb, 2026-12-01):

- Ícones são **emojis** (76 ocorrências em `cleanix/*.py`: `🧹 🧠 🥧 📈 🗄️ 🟩 🟪
  🐍 🎮 🧩 ⚙️ 📦…`), misturados a ícones simbólicos — desenho e cor variam por
  fonte de emoji e o conjunto parece improvisado.
- Cores digitadas uma a uma em `cleanix/styles.css` (~640 linhas) e repetidas
  em `cleanix/charts.py` e em markup Python (`#25CE60`, `#20C957`…), sem paleta
  central.
- Tela inicial: métricas do topo (Disco/Memória/CPU) ficam vazias durante a
  carga, gráfico de CPU é uma linha num card enorme, lista de discos apertada e
  com pouco contraste, item ativo do menu é um bloco laranja sólido.
- Diálogos: a Análise de espaço mostra a área de abas **branca** no tema
  escuro; botões grossos e desalinhados; Raio-X usa emojis nas "chips".

## Direção escolhida

**B · "CCleaner refinado"** (escolhida no companion visual, mockup em
`.superpowers/brainstorm/*/content/estilo-visual.html`):

- fundo azul-grafite bem escuro (`~#12151c`), menu lateral um tom mais escuro
  (`~#0d1016`);
- cartões com gradiente vertical sutil (`#1b202b → #171b24`) e borda fina
  translúcida (`rgba(255,255,255,.06)`), raio ~14 px;
- item ativo do menu: fundo em degradê laranja translúcido + traço laranja de
  3 px à esquerda + texto laranja claro (no lugar do bloco sólido);
- ícones de linha dentro de **"pastilhas"** (quadrado arredondado ~30 px com o
  fundo na cor do ícone a ~15 % de opacidade); uma cor por domínio
  (laranja = limpeza, verde = otimização/saúde, azul = disco, roxo = memória,
  âmbar = alertas…);
- botão primário verde com degradê e sombra suave; botões secundários
  discretos (fundo translúcido, borda fina);
- barras de progresso finas (6 px) com degradê na cor do domínio;
- tipografia mantida (Ubuntu/Cantarell), hierarquia por peso e opacidade.

## Escopo

**Decidido pelo usuário:** novo visual no app inteiro; reorganização de layout
**só na tela inicial**.

### Metas

1. **Sistema visual único** aplicado a janela principal e a todos os diálogos
   (`DetailsDialog`, `_ActionDialog`/Otimizador, `_PreviewCleanupDialog` e
   filhos, Ajustes, Configurações, Histórico, Saúde SMART, Comparar snapshots,
   Raio-X, Análise de espaço, diálogos de confirmação/informação).
2. **Zero emojis usados como ícone** na interface: todos trocados por ícones
   SVG próprios. (Emojis dentro de textos traduzidos, se houver, também saem.)
3. **Defeitos visíveis corrigidos** nos diálogos: área de abas branca, botões
   desproporcionais, campos desalinhados, contraste baixo em textos
   secundários.
4. **Tela inicial reorganizada** no espírito do mockup B (abaixo).
5. Gráficos Cairo seguindo a mesma paleta.

### Não-metas

- Não mudar funcionalidades, fluxos, textos (exceto remover emojis) nem regras
  de segurança (prévia/confirmação).
- Não reorganizar o layout interno dos diálogos — só estilo e correções.
- Não migrar para libadwaita.
- Não criar tema claro nesta rodada.
- **Relatórios exportados ficam de fora** (decidido pelo usuário): o relatório
  HTML do Raio-X, o resumo em texto/área de transferência e os exports
  JSON/CSV em `xray.py` mantêm visual e emojis atuais. O teste de "nenhum
  emoji" exclui explicitamente o código que gera esses relatórios. Restyle do
  relatório HTML pode ser uma rodada futura.
- Não inventar uma "nota de saúde" numérica: o anel continua refletindo o
  estado atual (ok/aviso/crítico, baseado no espaço livre).

### Anti-metas (seria fracasso mesmo funcionando)

- Diálogos com cara de outro app em relação à tela inicial.
- Ícones que mudam conforme o tema do sistema ou faltam no Flatpak.
- Perder legibilidade/acessibilidade conquistada (foco visível, contraste,
  layout em 1024×600, Enter seguro).
- Quebrar os 244 testes ou as ferramentas `tools/check_layout.py` e
  `tools/check_language.py`.

## Abordagens consideradas

1. **Reestilizar o GTK4 atual + conjunto de ícones próprio** — paleta central,
   CSS reescrito, ~30 ícones SVG de linha embarcados e recoloridos via CSS.
   Visual idêntico em qualquer distro e no Flatpak. **Escolhida.**
2. **Migrar para libadwaita** — widgets modernos prontos, mas exigiria
   reescrever boa parte de `dialogs.py` (~3 000 linhas) e puxa o visual para o
   "GNOME nativo", não para a direção B. Descartada.
3. **Igual à 1, com ícones simbólicos do tema do sistema** — mais barato, mas o
   desenho varia entre Yaru, Adwaita (Flatpak) e outros, e faltam ícones para
   itens como "cache de shaders" ou "pip". Descartada pela inconsistência.

## Como (decidido)

### Paleta central

- Um único lugar define as cores (proposta: `cleanix/theme.py` com constantes
  nomeadas, p. ex. `BG`, `SIDEBAR`, `CARD_TOP`, `CARD_BOTTOM`, `BORDER`,
  `TEXT`, `TEXT_MUTED`, `ORANGE`, `GREEN`, `BLUE`, `PURPLE`, `AMBER`, `RED`).
- `styles.css` usa `@define-color` com os mesmos nomes; `charts.py` e qualquer
  markup Python (`<span foreground=…>`) passam a ler de `theme.py`.
- Um teste garante que as cores do CSS e de `theme.py` não divergem (ou o CSS
  é gerado/substituído a partir de `theme.py` no carregamento — escolha do
  implementador).

### Ícones

- Conjunto: **Lucide** (licença ISC), ícones de linha, ~30 SVGs copiados para
  `cleanix/icons/scalable/actions/cleanix-<nome>-symbolic.svg`, com o arquivo de
  licença junto (`cleanix/icons/LICENSE.lucide`). Se faltar algum ícone no
  Lucide, desenhar no mesmo estilo (traço 2 px, grade 24 px).
- Carregados via `Gtk.IconTheme.get_for_display(...).add_search_path(...)` e
  usados com `Gtk.Image.new_from_icon_name('cleanix-…-symbolic')`; a cor vem do
  CSS (`color:`), aproveitando a recoloração de ícones simbólicos do GTK4.
- Um helper único substitui `emoji()` (`cleanixwindow.py`) e `_icon()`
  (`dialogs.py`): `icon(name, tone=None, size=…)`, com variante "pastilha"
  (`icon_tile(name, tone)`), onde `tone` ∈ {orange, green, blue, purple, amber,
  red, neutral} vira classe CSS.
- `CATEGORY_ICONS` passa a mapear categoria → (nome do ícone, tom).
- O caminho dos ícones fica dentro de `cleanix/`, então o Flatpak (que copia
  `cleanix/` inteiro) e o `install.sh` (que roda do diretório do projeto) não
  precisam de mudança além de verificação.
- Barra de título personalizada: botões minimizar/maximizar/fechar também viram
  ícones SVG (hoje `✕` e similares em texto).

### Tela inicial (layout novo)

Esboço (desktop largo; em 1024×600 as colunas quebram como hoje):

```
┌ menu ┐ ┌──────────── Saúde (2 col) ─────────────┐ ┌ Disco / Memória ┐
│ ...  │ │ (anel)  Seu sistema está saudável      │ │ 62%  148/239 GB │
│      │ │         Verificado hoje às 16:20       │ │ ▓▓▓▓▓▓░░░       │
│      │ │         [Revisar e limpar 2,48 GB]     │ │ 4,55 GB  ▓▓░░░  │
│      │ └────────────────────────────────────────┘ └─────────────────┘
│      │ [🧹 Limpeza      ] [↗ Otimização   ] [◷ Raio-X        ]   (atalhos)
│      │ ┌ Categorias de limpeza ─────────┐ ┌ CPU / RAM ao vivo ─────┐
│      │ │ ícone  Lixeira        567 MB   │ │ gráfico + legenda      │
│      │ │ ...                  (rosca)   │ │                        │
│      │ └────────────────────────────────┘ └────────────────────────┘
│      │ ┌ Discos conectados ─────────────────────────────────────────┐
│      │ └────────────────────────────────────────────────────────────┘
│      │ ┌ Últimas ações ─────────────────────────────────────────────┐
└──────┘ └────────────────────────────────────────────────────────────┘
```

**Nada do conteúdo atual some** (decisão do desenho, mantendo a não-meta de
não mudar funcionalidades). Onde cada coisa vai:

- Métricas do topo: três pastilhas **Disco, Memória e CPU** (o esboço abrevia).
- Cartão "Memória RAM" (usado/total, disponível, cache, gráfico ao vivo e botão
  **Liberar memória**) + linha "X% agora · N núcleos" da CPU → juntos num cartão
  **"Desempenho ao vivo"** com os dois gráficos e o botão Liberar memória.
- Cartão "Uso do Disco" (rosca usado/livre, legenda, total) → vira a cabeça do
  cartão **"Armazenamento"**, acima da lista de discos conectados, que mantém o
  botão **Atualizar** e o botão "Saúde (SMART)" por disco.
- A rosca das categorias de limpeza é **nova** e convive com a rosca de disco.

- **Cartão de saúde** com anel, título, hora da verificação e o botão primário
  "Revisar e limpar" mostrando o espaço recuperável quando conhecido.
- **Métricas** Disco/Memória/CPU em pastilhas com número grande, detalhe e
  barra em degradê; durante a carga mostram um estado "carregando" discreto
  (não um traço vazio).
- **Atalhos de ação** grandes para Limpeza, Otimização e Raio-X (os mesmos
  destinos do menu lateral), com ícone, título e uma linha de descrição.
- **Categorias de limpeza** em lista legível com ícone por categoria, tamanho à
  direita e rosca colorida por categoria (como no `mocup.png`).
- **CPU e memória ao vivo** num cartão mais compacto (hoje o gráfico de CPU é
  um card enorme com uma linha reta).
- **Discos conectados** com mais respiro, contraste melhor e partições
  alinhadas.
- **Últimas ações** com ícone de status, título e data alinhada.
- Item ativo do menu no estilo B; logo/topo com o ícone do app em pastilha.
  Os ícones do menu lateral (hoje ícones do tema do sistema) também passam a
  ser os SVG próprios.

**Telas estreitas (1024×600, ~790 px úteis):** abaixo de um limite de largura
do conteúdo (~1100 px, ajustável), as linhas de várias colunas empilham em uma
coluna (saúde → métricas → atalhos → categorias → desempenho → armazenamento →
últimas ações); acima disso, a grade do esboço. Implementação por verificação
de largura na alocação ou `Gtk.FlowBox`, a critério do implementador
(*decisão do desenho*).

**Textos e checagens:** é permitido criar **chaves de tradução novas** (títulos
dos novos cartões, descrição de uma linha de cada atalho, rótulo do botão com o
tamanho, p. ex. "Revisar e limpar · 2,48 GB") nos três catálogos (pt_BR, en,
es), e **atualizar `tools/check_layout.py`** para o novo layout. "Não quebrar as
checagens" significa que elas passam ao final, atualizadas (*decisão do
desenho*).

**Emoji × símbolo tipográfico** (*decisão do desenho*): saem os **pictogramas
coloridos** (🧹🧠🥧📈🗄️🟩🟪🐍🎮🧩⚙️📦🖥️ etc.) e os símbolos usados **sozinhos
como ícone de widget** (o `✓` do status, `✕`/`–`/`□` da barra de título,
`▸/▾` de expandir, o placeholder `⬤` do logo da distro → ícone genérico de
sistema). **Ficam** os símbolos tipográficos **dentro de textos**: `→`, `•`,
`●` de legenda, `▲▼` de ordenação de tabela e `⚠`/`✓`/`!`/`×` quando fazem parte
de uma frase ou lista. O teste de "nenhum emoji" mira faixas Unicode de
pictogramas (Emoji_Presentation / U+1F300–1FAFF e afins), não esses símbolos.

## Verificação

- `python3 -m unittest discover -s tests` continua verde; testes novos para o
  helper de ícones (todo nome usado existe no diretório), para a paleta e para
  "nenhum emoji como ícone" (varredura dos `.py` da UI).
- `tools/check_layout.py`/`check_language.py` passam.
- Capturas fora da tela (`xvfb-run`, `env -u WAYLAND_DISPLAY`,
  `tools/screenshot.py` e `tools/screenshot_dialog.py`, ampliado para os demais
  diálogos) em 1536×1000 e 1024×600, comparadas antes/depois.
- Nunca abrir o app na tela real do usuário sem pedido.

## Deixado para quem implementar

- Valores exatos de espaçamento, raios e opacidades, dentro da direção B.
- Escolha exata de cada ícone Lucide por item.
- Se `theme.py` gera o CSS ou se um teste só confere a sincronia.
- Ordem/granularidade dos commits.
