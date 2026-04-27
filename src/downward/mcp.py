from __future__ import annotations
from pathlib import Path
from mcp.server.fastmcp import FastMCP

from .config import load_config, Config
from .document import (
    get_doc_meta as _meta,
    get_section_content,
    set_section_content,
    create_doc_skeleton,
    validate_heading_structure,
    load_doc,
    VALID_STATUSES,
)
from .hierarchy import (
    get_children,
    get_siblings,
    get_descendants,
    check_hierarchy as _check_hierarchy,
    check_agent_depth,
    resolve_path,
    get_ancestors,
    _rel,
)
from .queue import (
    add_proposal,
    peek_next,
    pop_item,
    defer_item,
    list_items,
    VALID_TYPES,
)
from .lint import check_lint


mcp = FastMCP("downward")


def _cfg() -> Config:
    return load_config()


def _resolve(path_str: str, config: Config) -> Path:
    return resolve_path(path_str, config)


# ---------------------------------------------------------------------------
# Document tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_doc_meta(path: str) -> dict:
    """Return frontmatter, title, hierarchy position, and child count for a document."""
    cfg = _cfg()
    p = _resolve(path, cfg)
    if not p.exists():
        return {"error": f"Document not found: {path}"}
    doc = _meta(p)
    ancestors = [_rel(a, cfg) for a in get_ancestors(p, cfg)]
    children = get_children(p, cfg)
    return {
        "path": _rel(p, cfg),
        "title": doc.title,
        "parent": doc.parent,
        "last_update": doc.last_update,
        "status": doc.status,
        "ancestors": ancestors,
        "depth": len(ancestors),
        "children_count": len(children),
    }


@mcp.tool()
def get_section(path: str, heading: str) -> dict:
    """
    Return the content of one section.

    heading accepts:
    - Heading text: "## Section name" or "Section name"
    - Level:index: "2:0" (first ## section), "3:1" (second ### section)
    """
    cfg = _cfg()
    p = _resolve(path, cfg)
    if not p.exists():
        return {"error": f"Document not found: {path}"}
    content = get_section_content(p, heading)
    if content is None:
        return {"error": f"Section '{heading}' not found in {path}"}
    return {"path": path, "heading": heading, "content": content}


@mcp.tool()
def set_section(path: str, heading: str, content: str) -> dict:
    """
    Replace the content of one section. Blocked on human and external documents.

    heading accepts heading text or level:index notation (see get_section).
    content should include the heading line itself.
    """
    cfg = _cfg()
    p = _resolve(path, cfg)
    if not p.exists():
        return {"error": f"Document not found: {path}"}
    meta, _ = load_doc(p)
    status = meta.get("status", "joint")
    if status in ("human", "external"):
        return {"error": f"Cannot modify a '{status}' document: {path}"}
    if not set_section_content(p, heading, content):
        return {"error": f"Section '{heading}' not found in {path}"}
    return {"ok": True, "path": path, "heading": heading}


@mcp.tool()
def create_doc(path: str, parent: str, title: str, status: str = "joint") -> dict:
    """
    Create a new document with a skeleton (frontmatter + # title + ## Overview placeholder).

    Validates:
    - status must be joint, agent, or external (human docs are hand-written)
    - agent docs may not be more than 2 levels below the nearest joint ancestor
    """
    cfg = _cfg()
    if status not in ("joint", "agent", "external"):
        return {"error": f"Invalid status '{status}'. Choose: joint, agent, external"}
    p = _resolve(path, cfg)
    if p.exists():
        return {"error": f"Document already exists: {path}"}

    if status == "agent":
        parent_path = _resolve(parent, cfg)
        depth = 0
        current = parent_path
        visited: set[str] = set()
        found_joint = False
        while True:
            key = str(current)
            if key in visited:
                break
            visited.add(key)
            try:
                m, _ = load_doc(current)
            except Exception:
                break
            if m.get("status") == "joint":
                found_joint = True
                break
            depth += 1
            parent_str = m.get("parent")
            if not parent_str:
                break
            current = _resolve(parent_str, cfg)
        if found_joint and depth + 1 > 2:
            return {
                "error": (
                    f"Agent doc would be {depth + 1} levels below nearest joint "
                    f"ancestor (max 2). Use status 'joint' or reparent."
                )
            }

    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(create_doc_skeleton(title, parent, status))
    return {"ok": True, "path": _rel(p, cfg), "title": title, "status": status}


@mcp.tool()
def check_doc(path: str) -> dict:
    """
    Check a document for heading structure errors, lint violations, and line count.
    External documents are exempt from structure and lint checks.
    """
    cfg = _cfg()
    p = _resolve(path, cfg)
    if not p.exists():
        return {"error": f"Document not found: {path}"}
    meta, body = load_doc(p)
    status = meta.get("status", "joint")
    line_count = len(body.split("\n"))
    result: dict = {
        "path": path,
        "status": status,
        "line_count": line_count,
        "size_warning": line_count > 400,
        "heading_errors": [],
        "lint_issues": [],
    }
    if status == "external":
        return result
    result["heading_errors"] = validate_heading_structure(body)
    result["lint_issues"] = [
        {"line": i.line, "rule": i.rule, "message": i.message}
        for i in check_lint(body, cfg)
    ]
    return result


# ---------------------------------------------------------------------------
# Hierarchy tools
# ---------------------------------------------------------------------------

@mcp.tool()
def check_hierarchy() -> dict:
    """
    Check the full document hierarchy for:
    - Cycles in parent references
    - Broken parent references (parent file does not exist)
    - Orphaned documents (no parent, not the root)
    - Agent depth violations (agent doc more than 2 levels below nearest joint ancestor)
    """
    cfg = _cfg()
    return _check_hierarchy(cfg)


@mcp.tool()
def list_descendants(path: str) -> dict:
    """Return all descendants of a document in BFS (topological) order."""
    cfg = _cfg()
    p = _resolve(path, cfg)
    if not p.exists():
        return {"error": f"Document not found: {path}"}
    desc = get_descendants(p, cfg)
    return {"path": path, "count": len(desc), "descendants": [_rel(d, cfg) for d in desc]}


@mcp.tool()
def list_children(path: str) -> dict:
    """Return direct children of a document."""
    cfg = _cfg()
    p = _resolve(path, cfg)
    children = get_children(p, cfg)
    return {"path": path, "count": len(children), "children": [_rel(c, cfg) for c in children]}


@mcp.tool()
def list_siblings(path: str) -> dict:
    """Return siblings of a document (other children of the same parent)."""
    cfg = _cfg()
    p = _resolve(path, cfg)
    siblings = get_siblings(p, cfg)
    return {"path": path, "count": len(siblings), "siblings": [_rel(s, cfg) for s in siblings]}


# ---------------------------------------------------------------------------
# Queue tools
# ---------------------------------------------------------------------------

@mcp.tool()
def queue_proposal(
    type: str,
    target: str,
    summary: str,
    content: str,
    created_by: str = "agent",
) -> dict:
    """
    Append a proposal to the queue.

    type must be one of: consistency_fix, propagation_update, new_doc, new_section, lint_fix
    target is the path of the document this proposal concerns.
    summary is a one-line human-readable description.
    content is the full proposal markdown (what to do and why).
    """
    cfg = _cfg()
    if type not in VALID_TYPES:
        return {"error": f"Invalid type '{type}'. Valid: {', '.join(sorted(VALID_TYPES))}"}
    item_id = add_proposal(type, target, summary, content, created_by, cfg)
    return {"ok": True, "id": item_id}


@mcp.tool()
def queue_next() -> dict:
    """Peek at the first item in the queue without removing it."""
    cfg = _cfg()
    item = peek_next(cfg)
    if item is None:
        return {"empty": True}
    return {
        "id": item.id,
        "type": item.type,
        "target": item.target,
        "created": item.created,
        "created_by": item.created_by,
        "summary": item.summary,
        "content": item.content,
    }


@mcp.tool()
def queue_pop(id: str) -> dict:
    """Remove an item from the queue after the human has applied or dismissed it."""
    cfg = _cfg()
    if not pop_item(id, cfg):
        return {"error": f"Item '{id}' not found in queue"}
    return {"ok": True, "removed": id}


@mcp.tool()
def queue_defer(id: str) -> dict:
    """Move an item to the back of the queue (defer to later)."""
    cfg = _cfg()
    if not defer_item(id, cfg):
        return {"error": f"Item '{id}' not found in queue"}
    return {"ok": True, "deferred": id}


@mcp.tool()
def queue_list() -> dict:
    """Return a summary of all pending queue items."""
    cfg = _cfg()
    items = list_items(cfg)
    by_type: dict[str, int] = {}
    for i in items:
        by_type[i["type"]] = by_type.get(i["type"], 0) + 1
    return {"count": len(items), "by_type": by_type, "items": items}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
