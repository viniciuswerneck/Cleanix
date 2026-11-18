#!/usr/bin/env python3
"""Análise de espaço: arquivos/pastas grandes e duplicados (revisão)."""

from __future__ import annotations

import hashlib
import heapq
import os

SKIP_DIR_NAMES = {
    'proc', 'sys', 'dev', 'run', 'snap',
}
SKIP_ABS_PREFIXES = ('/proc', '/sys', '/dev', '/run')


def _should_skip_dir(path: str) -> bool:
    try:
        ap = os.path.abspath(path)
        for pref in SKIP_ABS_PREFIXES:
            if ap == pref or ap.startswith(pref + os.sep):
                return True
    except Exception:
        return True
    return False


def _normalize_excludes(exclude):
    out = []
    for item in (exclude or []):
        if not item:
            continue
        try:
            out.append(os.path.abspath(str(item)))
        except Exception:
            continue
    # longer paths first not necessary; just check prefixes
    return out


def _is_excluded(path: str, excludes) -> bool:
    if not excludes:
        return False
    try:
        ap = os.path.abspath(path)
    except Exception:
        return False
    for ex in excludes:
        if ap == ex or ap.startswith(ex + os.sep):
            return True
    return False


def _emit(progress, stage, **info):
    if progress:
        try:
            progress(stage, info)
        except Exception:
            pass


def _iter_walk(root: str, cancel=None, progress=None, exclude=None):
    """Percorre arquivos regulares sem seguir symlinks, rendendo (path, size)."""
    root = os.path.abspath(root)
    excludes = _normalize_excludes(exclude)
    stack = [root]
    seen_dirs = set()
    count = 0
    while stack:
        if cancel and cancel():
            return
        current = stack.pop()
        if _should_skip_dir(current) or _is_excluded(current, excludes):
            continue
        try:
            st = os.lstat(current)
            dir_key = (st.st_dev, st.st_ino)
            if dir_key in seen_dirs:
                continue
            seen_dirs.add(dir_key)
        except OSError:
            continue
        try:
            with os.scandir(current) as it:
                for entry in it:
                    if cancel and cancel():
                        return
                    try:
                        if entry.is_symlink():
                            continue
                        if _is_excluded(entry.path, excludes):
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            try:
                                sz = int(entry.stat(follow_symlinks=False).st_size)
                            except OSError:
                                continue
                            count += 1
                            if count % 200 == 0:
                                _emit(progress, 'scan', files=count)
                            yield entry.path, sz
                    except OSError:
                        continue
        except OSError:
            continue
    _emit(progress, 'scan', files=count)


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


def _file_hash(path: str, cancel=None):
    h = hashlib.sha256()
    try:
        with open(path, 'rb') as f:
            while True:
                if cancel and cancel():
                    return None
                chunk = f.read(1024 * 256)
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def find_duplicates(root: str, min_size: int = 1024 * 1024, top_groups: int = 50,
                    cancel=None, progress=None, exclude=None):
    """Encontra grupos de arquivos duplicados por conteúdo (tamanho+hash)."""
    root = os.path.abspath(root)
    by_size = {}
    cancelled = False
    _emit(progress, 'scan', files=0)

    for path, sz in _iter_walk(root, cancel=cancel, progress=progress,
                               exclude=exclude):
        if sz >= min_size:
            by_size.setdefault(sz, []).append(path)
    if cancel and cancel():
        cancelled = True


    groups = []
    candidates = [(sz, paths) for sz, paths in by_size.items() if len(paths) > 1]
    candidates.sort(key=lambda x: x[0] * (len(x[1]) - 1), reverse=True)
    total_candidates = sum(len(p) for _, p in candidates)
    hashed = 0
    _emit(progress, 'hash', done=0, total=total_candidates, groups=0)
    for sz, paths in candidates:
        if cancel and cancel():
            cancelled = True
            break
        by_prefix = {}
        for p in paths:
            if cancel and cancel():
                cancelled = True
                break
            pv = _file_hash_prefix(p, PREFIX_HASH_BYTES, cancel=cancel)
            hashed += 1
            if hashed % 20 == 0 or hashed == total_candidates:
                _emit(progress, 'hash', done=hashed,
                       total=total_candidates, groups=len(groups))
            if pv is None:
                if cancel and cancel():
                    cancelled = True
                continue
            by_prefix.setdefault(pv, []).append(p)
        if cancelled:
            break
        for pv, same_prefix in by_prefix.items():
            if len(same_prefix) <= 1:
                continue
            if sz <= PREFIX_HASH_BYTES:
                by_full = {pv: same_prefix}
            else:
                by_full = {}
                for p in same_prefix:
                    if cancel and cancel():
                        cancelled = True
                        break
                    hv = _file_hash(p, cancel=cancel)
                    if hv is None:
                        if cancel and cancel():
                            cancelled = True
                        continue
                    by_full.setdefault(hv, []).append(p)
            if cancelled:
                break
            for hv, same in by_full.items():
                if len(same) > 1:
                    groups.append({
                        'hash': hv,
                        'size': sz,
                        'count': len(same),
                        'wasted': sz * (len(same) - 1),
                        'files': sorted(same),
                    })
        if cancelled:
            break
    groups.sort(key=lambda g: g['wasted'], reverse=True)
    _emit(progress, 'hash', done=hashed, total=total_candidates, groups=len(groups))

    return {
        'groups': groups[:top_groups],
        'cancelled': bool(cancelled),
    }


def format_size(num_bytes):
    try:
        num = float(num_bytes)
    except Exception:
        return '0 B'
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if num < 1024 or unit == 'TB':
            if unit == 'B':
                return f"{int(num)} B"
            return f"{num:.1f} {unit}"
        num /= 1024.0
    return f"{num:.1f} TB"


def validate_trash_selection(selected_paths, duplicate_groups):
    """Valida seleção para lixeira: em duplicados, manter ao menos 1 cópia.

    duplicate_groups: lista de grupos como retornados por find_duplicates.
    Retorna (ok, error_key) onde error_key é chave i18n ou None.
    """
    selected = set(selected_paths or [])
    if not selected:
        return False, 'space.trash.none_selected'
    group_files = []
    for g in (duplicate_groups or []):
        files = list(g.get('files') or [])
        if len(files) > 1:
            group_files.append(files)
    for files in group_files:
        in_group = [f for f in files if f in selected]
        # if user selected some but all copies, block
        if in_group and len(in_group) >= len(files):
            return False, 'space.trash.keep_one'
    return True, None


def trash_paths(paths):
    """Move arquivos para a lixeira. Retorna (ok_count, errors)."""
    try:
        import gi
        gi.require_version('Gio', '2.0')
        from gi.repository import Gio
    except Exception as exc:
        return 0, [str(exc)]
    ok = 0
    errors = []
    for path in (paths or []):
        try:
            f = Gio.File.new_for_path(path)
            f.trash(None)
            ok += 1
        except Exception as exc:
            errors.append(f"{path}: {exc}")
    return ok, errors
