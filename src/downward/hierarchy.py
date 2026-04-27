from __future__ import annotations
from pathlib import Path
from typing import Optional
from .config import Config
from .document import load_doc


def resolve_path(path_str: str, config: Config) -> Path:
    """Resolve a doc path (relative to docs_root or absolute) to an absolute Path."""
    p = Path(path_str)
    if p.is_absolute():
        return p
    # Try relative to docs_path first, then project_root
    candidate = config.docs_path / p
    if candidate.exists():
        return candidate
    return config.docs_path / p


def all_docs(config: Config) -> list[Path]:
    if not config.docs_path.exists():
        return []
    return sorted(p for p in config.docs_path.rglob("*.md") if p.is_file())


def _rel(path: Path, config: Config) -> str:
    try:
        return str(path.relative_to(config.docs_path))
    except ValueError:
        return str(path)


def get_children(path: Path, config: Config) -> list[Path]:
    """Return docs whose parent field matches path."""
    try:
        target_rel = str(path.relative_to(config.docs_path))
    except ValueError:
        target_rel = str(path)

    result = []
    for doc in all_docs(config):
        try:
            meta, _ = load_doc(doc)
            parent = meta.get("parent", "")
            if parent and Path(parent).name == Path(target_rel).name:
                # Normalize comparison
                parent_resolved = resolve_path(parent, config)
                if parent_resolved == path or str(Path(parent)) == target_rel:
                    result.append(doc)
        except Exception:
            continue
    return result


def get_siblings(path: Path, config: Config) -> list[Path]:
    """Return other children of path's parent."""
    try:
        meta, _ = load_doc(path)
    except Exception:
        return []
    parent_str = meta.get("parent")
    if not parent_str:
        return []
    parent = resolve_path(parent_str, config)
    return [c for c in get_children(parent, config) if c != path]


def get_ancestors(path: Path, config: Config) -> list[Path]:
    """Return chain from immediate parent to root."""
    ancestors: list[Path] = []
    current = path
    visited: set[str] = set()
    while True:
        key = str(current)
        if key in visited:
            break
        visited.add(key)
        try:
            meta, _ = load_doc(current)
        except Exception:
            break
        parent_str = meta.get("parent")
        if not parent_str:
            break
        parent = resolve_path(parent_str, config)
        ancestors.append(parent)
        current = parent
    return ancestors


def get_descendants(path: Path, config: Config) -> list[Path]:
    """BFS over all descendants."""
    result: list[Path] = []
    queue = [path]
    visited: set[str] = set()
    while queue:
        current = queue.pop(0)
        key = str(current)
        if key in visited:
            continue
        visited.add(key)
        children = get_children(current, config)
        result.extend(children)
        queue.extend(children)
    return result


def check_agent_depth(path: Path, config: Config) -> Optional[str]:
    """Return error string if agent doc violates the max-2-levels-below-joint rule."""
    try:
        meta, _ = load_doc(path)
    except Exception:
        return None
    if meta.get("status") != "agent":
        return None
    depth = 0
    for ancestor in get_ancestors(path, config):
        depth += 1
        try:
            anc_meta, _ = load_doc(ancestor)
        except Exception:
            continue
        if anc_meta.get("status") == "joint":
            if depth > 2:
                return (
                    f"{_rel(path, config)}: agent doc is {depth} levels below "
                    f"nearest joint ancestor (max 2)"
                )
            return None
    return None


def check_hierarchy(config: Config) -> dict:
    docs = all_docs(config)
    issues: dict[str, list[str]] = {
        "cycles": [],
        "broken_parent_refs": [],
        "orphans": [],
        "agent_depth_violations": [],
    }

    # Cycle detection via ancestor walk
    seen_cycles: set[str] = set()
    for doc in docs:
        visited: set[str] = set()
        current = doc
        chain: list[str] = [_rel(doc, config)]
        while True:
            key = str(current)
            if key in visited:
                cycle_sig = " -> ".join(chain)
                if cycle_sig not in seen_cycles:
                    seen_cycles.add(cycle_sig)
                    issues["cycles"].append(f"Cycle: {cycle_sig}")
                break
            visited.add(key)
            try:
                meta, _ = load_doc(current)
            except Exception:
                break
            parent_str = meta.get("parent")
            if not parent_str:
                break
            parent = resolve_path(parent_str, config)
            chain.append(_rel(parent, config))
            current = parent

    for doc in docs:
        try:
            meta, _ = load_doc(doc)
        except Exception:
            continue
        parent_str = meta.get("parent")
        if parent_str:
            if not resolve_path(parent_str, config).exists():
                issues["broken_parent_refs"].append(_rel(doc, config))
        elif doc != config.root_doc_path:
            issues["orphans"].append(_rel(doc, config))
        violation = check_agent_depth(doc, config)
        if violation:
            issues["agent_depth_violations"].append(violation)

    return issues
