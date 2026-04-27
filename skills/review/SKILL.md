---
name: downward-review
description: This skill should be used when the user runs "/downward:review", asks to "review the queue", "review pending proposals", "process the queue", "work through documentation proposals", "go through the pending items", "apply proposals", or "let's go through the backlog". Steps through the proposal queue one item at a time with human decisions.
version: 0.1.0
---

# downward:review

Step through the pending proposal queue one item at a time. Each item is presented for a human decision before moving to the next.

For full MCP tool signatures and return shapes, see `references/mcp-tools.md`.

## Review loop

Repeat the following cycle until the queue is empty or the user stops:

### 1 — Fetch next item

Call `queue_next()` via the `downward` MCP server.

If the result is `{"empty": true}`, report "Queue is empty." and stop.

### 2 — Re-evaluate for staleness

Before presenting the proposal to the user, verify it is still valid:

- Call `check_doc(target)` to read the current state of the target document.
- Compare the current document content against what the proposal assumes.
- If the proposal is already resolved (e.g. a lint fix for a line that no longer exists), auto-dismiss it: call `queue_pop(id)` and loop back to step 1.
- If the proposal is partially outdated, pop it with `queue_pop(id)`, rewrite the content to reflect current reality, and re-add it with `queue_proposal(...)`. Then present the updated version.

### 3 — Present the item

Show the user:

```
[type] target/path.md
Summary: <one-line summary>

<full proposal content>
```

Then ask: **Apply / Dismiss / Defer / Discuss?**

### 4 — Handle the decision

**Apply** — Execute the proposed change using the appropriate MCP tool:

| Proposal type | MCP action |
|---------------|-----------|
| `lint_fix` | `set_section` with corrected content |
| `consistency_fix` | `set_section` with the fix applied |
| `new_section` | `set_section` to insert the new section |
| `new_doc` | `create_doc` with proposed path, parent, title, and status |
| `propagation_update` | `set_section` or `create_doc` depending on the proposal |

After applying, call `queue_pop(id)`.

**Dismiss** — Call `queue_pop(id)` without making any change.

**Defer** — Call `queue_defer(id)`. The item moves to the back of the queue. Loop to step 1.

**Discuss** — Enter a discussion with the user to clarify, modify, or partially apply the proposal. Once a decision is reached, apply or dismiss accordingly, then call `queue_pop(id)`.

### 5 — Loop

After each Apply, Dismiss, or completed Discuss decision, automatically fetch and present the next item (back to step 1). Do not wait for the user to say "next".

The user can interrupt the loop at any time by saying "stop", "pause", "enough", or similar.

## Constraints

- Never modify a document with `status: human` or `status: external`. If a proposal targets these, dismiss it and explain. See `references/mcp-tools.md` → `set_section` for the blocked statuses. For status definitions, see `references/document-statuses.md` in the `downward-context` skill.
- When applying a `new_doc` proposal, the `create_doc` tool enforces the `agent` depth constraint automatically — if it returns an error, present it to the user before dismissing.

## After the queue is empty

Report a summary: how many items were applied, dismissed, deferred. If deferred items remain, remind the user.

## Additional Resources

- `references/mcp-tools.md` — full tool signatures, parameters, and return shapes
