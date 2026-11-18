# Desempenho na Análise de espaço — Desenho

**Item do roadmap:** 3.2 — ajustes na análise de espaço para pastas grandes.
**Data:** 2026-11-18

## Intenção

Reduzir memória e leituras desnecessárias na Análise de espaço (`cleanix/space.py`)
para pastas com muitos arquivos, preservando resultados, cancelamento, progresso e
as assinaturas públicas usadas por testes e pelo diálogo.

## Estado atual

- `scan_largest` percorre a árvore e guarda todos os `(path, size)` em
  `file_records`, depois calcula o ranking e os tamanhos agregados de pastas em
  um segundo passe sobre essa lista.
- `find_duplicates` faz sua própria varredura completa (o diálogo executa as duas
  análises em sequência) e calcula SHA-256 inteiro de todos os candidatos com
  mesmo tamanho.
- O diálogo chama `space.scan_largest(..., top_files=40, top_dirs=25, min_size=...)`
  e `space.find_duplicates(..., min_size=1024*1024, top_groups=30)`.

## Objetivos

- Diminuir o pico de memória de `scan_largest` em árvores grandes.
- Evitar hashes completos quando um pré-filtro por conteúdo já distingue arquivos
  do mesmo tamanho.
- Manter contratos: mesmas chaves/shape de retorno, mesmos parâmetros, cancelamento
  e callbacks de progresso compatíveis.

## Não-objetivos

- Mudar a UI, textos ou categorias de análise.
- Alterar regras de segurança, exclusões, symlinks ou o que pode ser movido à
  Lixeira.
- Paralelismo com threads (risco de I/O e complexidade desnecessária agora).

## Abordagem escolhida

Otimizações internas por função, mantendo as APIs públicas:

- **`scan_largest`:** uma varredura que, por arquivo, (1) soma `size` em
  `dir_sizes` subindo até `root` (sem armazenar todos os registros), (2) mantém
  um heap limitado aos maiores `top_files` com `size >= min_size`, e (3) conta
  `total_files_scanned`. O resultado final ordena apenas esses conjuntos
  limitados (`files[:top_files]`, `dirs[:top_dirs]`).
- **`find_duplicates`:** preserva a varredura e o agrupamento por tamanho; para
  grupos com colisão de tamanho calcula primeiro o hash de um bloco inicial
  (prefixo, ex.: 64 KiB) e só calcula o SHA-256 completo dentro dos subgrupos
  que permanecem iguais. Contagem/progresso de hash refletem os arquivos
  efetivamente lidos para decisão.
- **Reuso interno:** extrair a lógica comum de travessia/skip/exclusão para
  helpers internos quando reduzir duplicação sem mudar comportamento.

## Verificação

Testes unitários existentes de `tests/test_space.py` devem continuar verdes; novos
testes cobrem heap/top-N, agregação por diretório sem lista completa e o
curto-circuito do pré-hash (arquivos de mesmo tamanho e prefixo diferente não
exigem hash completo). Suíte completa verde ao final.