# Desempenho na Análise de espaço — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reduzir memória e leituras desnecessárias na análise de espaço para pastas grandes, preservando resultados e contratos públicos.

**Architecture:** `scan_largest` passa a agregar tamanhos de diretórios e manter um heap dos maiores arquivos durante uma única travessia, sem lista de todos os registros. `find_duplicates` reutiliza a travessia comum e aplica pré-hash por prefixo antes do SHA-256 completo em grupos com colisão de tamanho.

**Tech Stack:** Python 3.10+, stdlib (`heapq`, `hashlib`, `os`), unittest.

**Spec:** `docs/superpowers/specs/2026-11-18-space-performance-design.md`

## Global Constraints

- Não alterar assinaturas públicas nem o shape de retorno de `scan_largest`, `find_duplicates`, `format_size`, `validate_trash_selection`, `trash_paths`.
- Preservar cancelamento (`cancel`), callbacks `progress(stage, info)`, exclusões, `min_size`, e regras de symlink/dirs especiais (`/proc`, `/sys`, `/dev`, `/run`, `snap` por nome).
- `scan_largest` continua retornando `files`, `dirs`, `cancelled`, `total_files_scanned`; `dirs` exclui a raiz.
- `find_duplicates` continua retornando grupos com `hash` (SHA-256 do arquivo inteiro), `size`, `count`, `wasted`, `files` ordenados.
- Sem dependências novas; sem mudança de UI/textos.
- Verificação final: `python3 -m unittest discover -s tests` verde.

## Review Focus

- **Top-N correto:** `scan_largest` deve retornar os maiores arquivos (>= `min_size`) e diretórios por tamanho agregado, não os menores; ordenar desc e limitar a `top_files`/`top_dirs`.
- **Agregação de diretórios:** cada arquivo soma seu tamanho em todos os ancestrais até `root` (inclusive `root` no acumulador interno, mas `root` não aparece em `dirs`), sem depender de lista global de arquivos.
- **Pré-hash seguro:** arquivos com mesmo tamanho e mesmo conteúdo devem permanecer no mesmo grupo com o `hash` SHA-256 completo correto; arquivos com mesmo tamanho mas prefixo diferente não devem ser lidos por completo para comparação.
- **Cancelamento/progresso:** `cancelled` e emissões `progress('scan'|'hash', ...)` continuam ocorrendo; cancelamento durante hash parcial/completo não trava nem devolve grupos inválidos.
- **Min_size/exclusões/symlinks:** filtros continuam idênticos aos atuais (regressão coberta pelos testes existentes).

---

### Task 1: Reusar a travessia em `find_duplicates`

**Files:**
- Modify: `cleanix/space.py`
- Test: `tests/test_space.py`

**Interfaces:**
- Consumes: `_iter_walk(root, cancel=None, progress=None, exclude=None) -> Iterator[(path, size)]`.
- Produces: `find_duplicates` implementada consumindo `_iter_walk`, eliminando o loop de `scandir` duplicado, com comportamento idêntico.

- [ ] **Step 1: Write the failing/guard test**

Adicione em `tests/test_space.py` um teste que fixe o contrato de progresso/contagem durante varredura de duplicados (hoje emitido pelo loop interno; após refatoração deve vir de `_iter_walk`):

```python
class DuplicateProgressTest(unittest.TestCase):
    def test_reports_scan_progress(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for i in range(205):
                (root / f'f{i}.bin').write_bytes(b'x' * 1024)
            events = []

            def progress(stage, info):
                events.append((stage, dict(info)))

            space.find_duplicates(str(root), min_size=1, progress=progress)
            scan_events = [e for e in events if e[0] == 'scan']
            self.assertTrue(scan_events)
            self.assertEqual(scan_events[-1][1].get('files'), 205)
```

- [ ] **Step 2: Run test to verify baseline**

Run: `python3 -m unittest tests.test_space.DuplicateProgressTest -v`
Expected: PASS com a implementação atual (este passo confirma o contrato a preservar).

- [ ] **Step 3: Refactor `find_duplicates` to consume `_iter_walk`**

Em `cleanix/space.py`, substitua o bloco de travessia manual de `find_duplicates` (pilha/scandir/seen_dirs/count) por iteração sobre `_iter_walk`:

```python
    for path, sz in _iter_walk(root, cancel=cancel, progress=progress, exclude=exclude):
        if sz >= min_size:
            by_size.setdefault(sz, []).append(path)
    cancelled = bool(cancel and cancel())
    if cancel and cancel():
        cancelled = True
```

Remova variáveis/estado de walk não usados (`excludes` normalizado local, `stack`, `seen_dirs`, `count`, emissões de scan manuais) mantendo o restante da função (candidatos, hashing, grupos, progresso de hash, retorno). Garanta que `cancelled` reflita cancelamento observado (inclusive se o iterador terminar por cancelamento).

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_space -v`
Expected: PASS (todos os testes existentes e o novo).

- [ ] **Step 5: Commit**

```bash
git add cleanix/space.py tests/test_space.py
git commit -m "refactor(space): reutiliza travessia na busca de duplicados"
```

---

### Task 2: `scan_largest` em fluxo com heap e agregação online

**Files:**
- Modify: `cleanix/space.py`
- Test: `tests/test_space.py`

**Interfaces:**
- Produces: `scan_largest(root, top_files=50, top_dirs=30, cancel=None, progress=None, exclude=None, min_size=0)` com mesmo retorno, sem armazenar lista de todos os arquivos.

- [ ] **Step 1: Write the failing tests**

Adicione em `tests/test_space.py`:

```python
import heapq


class LargestStreamingTest(unittest.TestCase):
    def test_returns_top_files_by_size(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for i, size in enumerate([10, 50, 20, 40, 30]):
                (root / f'f{i}.bin').write_bytes(b'x' * size)
            result = space.scan_largest(str(root), top_files=2, top_dirs=5)
            self.assertEqual([f['size'] for f in result['files']], [50, 40])

    def test_dir_sizes_accumulate_across_nested_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            a = root / 'a'
            b = a / 'b'
            b.mkdir(parents=True)
            (a / 'one.bin').write_bytes(b'x' * 10)
            (b / 'two.bin').write_bytes(b'y' * 30)
            result = space.scan_largest(str(root), top_files=10, top_dirs=10)
            sizes = {Path(item['path']).name: item['size']
                     for item in result['dirs']}
            self.assertEqual(sizes.get('b'), 30)
            self.assertEqual(sizes.get('a'), 40)
            self.assertNotIn(Path(root).name, sizes)
```

- [ ] **Step 2: Run tests to verify baseline**

Run: `python3 -m unittest tests.test_space.LargestStreamingTest -v`
Expected: PASS com a implementação atual (contrato a preservar).

- [ ] **Step 3: Implement streaming `scan_largest`**

Em `cleanix/space.py`, adicione `import heapq` e reimplemente `scan_largest`:

```python
def scan_largest(root: str, top_files: int = 50, top_dirs: int = 30,
                 cancel=None, progress=None, exclude=None, min_size: int = 0):
    """Retorna maiores arquivos e diretórios (tamanho agregado) sob root."""
    root = os.path.abspath(root)
    cancelled = False
    total = 0
    top_heap = []  # (size, seq, path) mantém os maiores top_files
    dir_sizes = {}
    seq = 0
    _emit(progress, 'scan', files=0)
    try:
        for path, sz in _iter_walk(root, cancel=cancel, progress=progress, exclude=exclude):
            total += 1
            if sz >= int(min_size or 0):
                heapq.heappush(top_heap, (sz, seq, path))
                seq += 1
                if len(top_heap) > top_files:
                    heapq.heappop(top_heap)
            parent = os.path.dirname(path)
            cur = parent
            while True:
                if not (cur == root or cur.startswith(root + os.sep)):
                    break
                dir_sizes[cur] = dir_sizes.get(cur, 0) + sz
                if cur == root:
                    break
                nxt = os.path.dirname(cur)
                if nxt == cur:
                    break
                cur = nxt
        if cancel and cancel():
            cancelled = True
    except Exception:
        pass
    if cancel and cancel():
        cancelled = True

    files = [{'path': p, 'size': s} for s, _seq, p in top_heap]
    files.sort(key=lambda x: x['size'], reverse=True)

    _emit(progress, 'dirs', files=total)
    dirs = [{'path': p, 'size': s} for p, s in dir_sizes.items() if p != root]
    dirs.sort(key=lambda x: x['size'], reverse=True)

    return {
        'files': files[:top_files],
        'dirs': dirs[:top_dirs],
        'cancelled': bool(cancelled),
        'total_files_scanned': total,
    }
```

Confirme que não há mais uso de `file_records`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_space -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/space.py tests/test_space.py
git commit -m "perf(space): calcula maiores arquivos e pastas em fluxo"
```

---

### Task 3: Pré-hash por prefixo em `find_duplicates`

**Files:**
- Modify: `cleanix/space.py`
- Test: `tests/test_space.py`

**Interfaces:**
- Produces: helper interno `_file_hash_prefix(path, limit, cancel=None) -> str | None` (sha256 hex do prefixo) e hashing em dois estágios; `find_duplicates` retorna o mesmo `hash` completo de antes.

- [ ] **Step 1: Write the failing tests**

Adicione em `tests/test_space.py`:

```python
class DuplicatePrefixHashTest(unittest.TestCase):
    def test_same_size_different_prefix_not_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            size = 2 * 1024 * 1024
            (root / 'a.bin').write_bytes(b'A' + b'x' * (size - 1))
            (root / 'b.bin').write_bytes(b'B' + b'x' * (size - 1))
            result = space.find_duplicates(str(root), min_size=1)
            self.assertEqual(result['groups'], [])

    def test_same_content_still_grouped_with_full_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            content = (b'abc123' * 400000)[:2 * 1024 * 1024]
            (root / 'a.bin').write_bytes(content)
            (root / 'b.bin').write_bytes(content)
            result = space.find_duplicates(str(root), min_size=1)
            self.assertEqual(len(result['groups']), 1)
            group = result['groups'][0]
            self.assertEqual(group['count'], 2)
            self.assertEqual(len(group['hash']), 64)
            self.assertEqual(
                group['hash'],
                hashlib.sha256(content).hexdigest())
```

Adicione `import hashlib` no topo de `tests/test_space.py` se ainda não existir.

- [ ] **Step 2: Run tests to verify baseline**

Run: `python3 -m unittest tests.test_space.DuplicatePrefixHashTest -v`
Expected: PASS com a implementação atual (contrato de resultado a preservar).

- [ ] **Step 3: Implement prefix pre-hash**

Em `cleanix/space.py`, defina a constante e o helper:

```python
PREFIX_HASH_BYTES = 64 * 1024


def _file_hash_prefix(path: str, limit: int = PREFIX_HASH_BYTES, cancel=None):
    h = hashlib.sha256()
    try:
        with open(path, 'rb') as f:
            remaining = limit
            while remaining > 0:
                if cancel and cancel():
                    return None
                chunk = f.read(min(1024 * 256, remaining))
                if not chunk:
                    break
                h.update(chunk)
                remaining -= len(chunk)
        return h.hexdigest()
    except OSError:
        return None
```

Na etapa de hashing de `find_duplicates`, para cada `(sz, paths)` com colisão de tamanho: primeiro agrupe por `_file_hash_prefix` (marcando cada candidato como “decidido” ao obter o prefixo, incrementando `hashed` e emitindo progresso como hoje, uma vez por arquivo). Para subgrupos com >1 caminho, se `sz <= PREFIX_HASH_BYTES` o hash do prefixo já é o hash completo; caso contrário calcule `_file_hash` completo e agrupe por ele para formar os grupos finais (o campo `hash` do grupo deve ser o SHA-256 completo). Preserve `cancelled` em leituras parciais.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_space -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cleanix/space.py tests/test_space.py
git commit -m "perf(space): adiciona pré-hash por prefixo na detecção de duplicados"
```

---

### Task 4: Verificação final e fechamento do roadmap

**Files:**
- Modify: `docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md`

**Interfaces:**
- Consumes: Tasks 1–3 completas.
- Produces: 3.2 marcado como concluído com nota objetiva.

- [ ] **Step 1: Run full verification**

Run: `python3 -m unittest discover -s tests`
Expected: todos os testes OK.

Run: `python3 -m py_compile cleanix/space.py`
Expected: sem saída de erro.

- [ ] **Step 2: Update roadmap**

Em `docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md`:
- marque `3.2` como `[x]` com nota curta: varredura em fluxo (heap/agregação online) e pré-hash por prefixo em duplicados, contratos preservados;
- atualize “Última verificação” e “Próximos passos sugeridos” (remova 3.2, mantenha 3.3 e 2.3).

- [ ] **Step 3: Commit**

```bash
git add docs/superpowers/plans/2026-11-16-cleanix-improvement-roadmap.md
git commit -m "docs: conclui otimizações de desempenho da análise de espaço"
```
