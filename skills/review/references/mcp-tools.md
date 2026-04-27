# Downward MCP Tools Reference

All tools are exposed by the `downward` MCP server. Call them as `mcp__downward__<tool_name>`.

## Document tools

### `get_doc_meta(path)`
Returns metadata and hierarchy position for a document.

**Parameters:** `path` (string) — path relative to docs_root, e.g. `"features/auth.md"`

**Returns:**
```json
{
  "path": "features/auth.md",
  "title": "Authentication",
  "parent": "features.md",
  "last_update": "2026-04-25",
  "status": "joint",
  "ancestors": ["features.md", "ROOT.md"],
  "depth": 2,
  "children_count": 3
}
```

**Errors:** `{"error": "Document not found: ..."}` if path does not exist.

---

### `get_section(path, heading)`
Returns the content of one section of a document.

**Parameters:**
- `path` — document path (relative to docs_root)
- `heading` — section identifier, one of:
  - Heading text: `"## Section name"` or `"Section name"`
  - Level:index: `"2:0"` (first `##`), `"3:1"` (second `###`)

**Returns:**
```json
{
  "path": "features/auth.md",
  "heading": "## Overview",
  "content": "## Overview\n\nContent here..."
}
```

**Errors:** `{"error": "Section '...' not found in ..."}` if heading not found.

---

### `set_section(path, heading, content)`
Replaces the content of one section. **Blocked** on `human` and `external` documents.

**Parameters:**
- `path` — document path (relative to docs_root)
- `heading` — section identifier (same formats as `get_section`)
- `content` — full replacement text, must include the heading line itself

**Returns:** `{"ok": true, "path": "...", "heading": "..."}`

**Errors:** `{"error": "Cannot modify a 'human' document: ..."}` if blocked by status.

---

### `create_doc(path, parent, title, status)`
Creates a new document with skeleton frontmatter and placeholder body.

**Parameters:**
- `path` — new document path (relative to docs_root)
- `parent` — parent document path
- `title` — document title (used for the `# heading`)
- `status` — `"joint"` | `"agent"` | `"external"` (default `"joint"`)

**Returns:** `{"ok": true, "path": "...", "title": "...", "status": "..."}`

**Errors:**
- `{"error": "Document already exists: ..."}` if path is taken
- `{"error": "Agent doc would be N levels below nearest joint ancestor (max 2). ..."}` if depth constraint violated

---

### `check_doc(path)`
Reports structure violations, lint issues, and line count for a document. External documents are exempt from all checks.

**Parameters:** `path` — document path (relative to docs_root)

**Returns:**
```json
{
  "path": "features/auth.md",
  "status": "joint",
  "line_count": 87,
  "size_warning": false,
  "heading_errors": ["Line 12: heading jumps from level 1 to 3"],
  "lint_issues": [
    {"line": 5, "rule": "trailing-whitespace", "message": "Trailing whitespace"},
    {"line": 23, "rule": "bare-url", "message": "Bare URL — use [text](url) format"}
  ]
}
```

`size_warning` is `true` when `line_count > 400`.

---

## Hierarchy tools

### `check_hierarchy()`
Validates the entire documentation tree.

**Parameters:** none

**Returns:**
```json
{
  "cycles": [],
  "broken_parent_refs": ["orphaned/stray.md"],
  "orphans": [],
  "agent_depth_violations": ["deep/nested/doc.md: agent doc is 3 levels below nearest joint ancestor (max 2)"]
}
```

Empty arrays mean no issues.

---

### `list_descendants(path)`
Returns all descendants in BFS (topological) order.

**Parameters:** `path`

**Returns:**
```json
{
  "path": "ROOT.md",
  "count": 14,
  "descendants": ["features.md", "features/auth.md", "features/billing.md", ...]
}
```

---

### `list_children(path)`
Returns direct children only.

**Parameters:** `path`

**Returns:**
```json
{"path": "features.md", "count": 3, "children": ["features/auth.md", "features/billing.md", "features/export.md"]}
```

---

### `list_siblings(path)`
Returns other children of the same parent.

**Parameters:** `path`

**Returns:**
```json
{"path": "features/auth.md", "count": 2, "siblings": ["features/billing.md", "features/export.md"]}
```

---

## Queue tools

### `queue_proposal(type, target, summary, content, created_by)`
Appends a new proposal to the queue.

**Parameters:**
- `type` — one of: `"consistency_fix"` | `"propagation_update"` | `"new_doc"` | `"new_section"` | `"lint_fix"`
- `target` — path of the document the proposal concerns
- `summary` — one-line human-readable description
- `content` — full proposal markdown (what to do and why)
- `created_by` — agent name, e.g. `"doc-checker"` (default `"agent"`)

**Returns:** `{"ok": true, "id": "a1b2c3d4"}`

---

### `queue_next()`
Peeks at the first queue item without removing it.

**Parameters:** none

**Returns:**
```json
{
  "id": "a1b2c3d4",
  "type": "lint_fix",
  "target": "features/auth.md",
  "created": "2026-04-25T10:00:00",
  "created_by": "doc-checker",
  "summary": "trailing-whitespace: 3 occurrences",
  "content": "## lint_fix — features/auth.md\n\n**Summary:** ..."
}
```

Returns `{"empty": true}` when queue is empty.

---

### `queue_pop(id)`
Removes an item from the queue (after applying or dismissing).

**Parameters:** `id` — item ID from `queue_next()` or `queue_list()`

**Returns:** `{"ok": true, "removed": "a1b2c3d4"}`

**Note:** There is no queue-update tool. To update a proposal's content before presenting it to the user, pop it, modify the text locally, then re-add it with `queue_proposal`.

---

### `queue_defer(id)`
Moves an item to the back of the queue.

**Parameters:** `id`

**Returns:** `{"ok": true, "deferred": "a1b2c3d4"}`

---

### `queue_list()`
Returns a summary of all pending items.

**Parameters:** none

**Returns:**
```json
{
  "count": 5,
  "by_type": {"lint_fix": 2, "new_doc": 2, "consistency_fix": 1},
  "items": [
    {"id": "a1b2c3d4", "type": "lint_fix", "target": "features/auth.md", "summary": "...", "created": "...", "created_by": "doc-checker"},
    ...
  ]
}
```
