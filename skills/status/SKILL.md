---
name: downward-status
description: This skill should be used when the user runs "/downward:status", asks for "downward status", "queue overview", "documentation overview", "how many items are in the queue", "show the hierarchy", "show the docs tree", or "what is pending". Shows a concise summary of the project's documentation state.
version: 0.1.0
---

# downward:status

Show a concise overview of the current downward project: hierarchy shape, pending queue, and any structural issues.

## Procedure

### Step 1 — Verify the project is initialized

Check whether `.downward/config.md` exists. If it does not, report:

```
No downward project found in this directory.
Run /downward:init to initialize one.
```

Then stop.

### Step 2 — Load configuration

Read `.downward/config.md` to get `docs_root` and `root_doc`. The MCP server resolves paths relative to `docs_root`, so use `<root_doc>` directly (e.g. `ROOT.md`) when calling MCP tools — do not prepend `docs_root`.

### Step 3 — Load queue summary

Call `queue_list()` via the `downward` MCP server. Note the total count and the per-type breakdown.

If the queue file does not exist or the call fails, report "queue unavailable" and continue — do not abort status.

### Step 4 — Check hierarchy

Call `check_hierarchy()`. Note any issues in the four categories: cycles, broken_parent_refs, orphans, agent_depth_violations.

### Step 5 — Count documents and depth

Call `list_descendants(<root_doc>)` (e.g. `list_descendants("ROOT.md")`). This returns all descendant paths in BFS order. The total document count is `descendants.count + 1` (the root itself). The max depth is the number of path separators in the deepest descendant path (e.g. `features/auth/oauth.md` is depth 3).

If the root document does not exist, report:

```
Root document not found: <root_doc>
The project may be partially initialized. Run /downward:init.
```

### Step 6 — Render output

Present the following format:

```
Hierarchy   <N> docs, max depth <D>
Queue       <N> pending  (<type>: N, <type>: N, ...)
```

If the queue is empty, show:

```
Queue       empty
```

Then show issues found by `check_hierarchy()`:

```
Issues      none
```

or, if issues exist:

```
Issues      ⚠ Cycle detected: ROOT.md -> features.md -> ROOT.md
            ⚠ Broken parent ref: stray/doc.md
            ⚠ Orphan: unlisted.md
            ⚠ Agent depth violation: deep/nested/doc.md (3 levels, max 2)
```

### Step 7 — Offer next action

If the queue is non-empty, suggest: "Run `/downward:review` to process the queue."

If there are hierarchy issues, suggest resolving them before adding more content, since cycles and broken refs can cause propagation errors.
