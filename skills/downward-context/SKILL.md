---
name: downward-context
description: This skill should be used whenever `.downward/config.md` exists in the project root, or when the user is working on markdown files that contain a `parent:` frontmatter field indicating they belong to a downward hierarchy. Also load when the user mentions "downward", "the queue", or "the doc hierarchy". Loads grounding rules and project orientation to prevent agent drift during documentation sessions.
version: 0.1.0
---

# downward-context

Load project orientation and grounding rules when working inside a downward documentation project. This skill is the single source of behavioral constraints for all documentation work in a downward project.

## Activation check

Before acting on any markdown document, check whether `.downward/config.md` exists in the project root. If it does not exist, this skill does not apply.

## What to load

### Project configuration

Read `.downward/config.md` to establish:
- `docs_root` — all documentation lives here; never access files outside this folder
- `root_doc` — the root of the hierarchy
- Lint and size rules in effect

### Queue depth

Call `queue_list()` via the `downward` MCP server. If the queue is non-empty, note the count and mention it to the user at the first natural opportunity: "There are N pending proposals in the queue — run `/downward:review` when ready."

### Current document position

If the user is working on a specific document, call `get_doc_meta(path)` to establish:
- Its `status` (human / joint / agent / external)
- Its depth and ancestors
- Its children count

Hold this context for the duration of the session.

## Grounding rules (always active)

These rules apply for the entire session once this skill loads. For full status definitions and the constraint table, see `references/document-statuses.md`.

**Document status enforcement:**
- `human` — read and comment only; never write, never queue proposals targeting the content
- `joint` — queue proposals; apply only during `/downward:review` with human approval
- `agent` — may be edited directly; verify depth constraint before creating new agent docs (max 2 levels below nearest `joint` ancestor; the `create_doc` MCP tool enforces this)
- `external` — read only; skip all lint and structure checks

**Queue discipline:**
- Do not apply changes to `joint` documents spontaneously — queue a proposal instead
- One proposal per issue; do not batch unrelated changes into a single queue item
- Include enough context in proposals that they remain interpretable after the document changes

**Hierarchy integrity:**
- Always set the `parent` field when creating a new document
- After significantly modifying a document, mentally check: do its direct children and siblings need to reflect this change? If yes, the `propagation-planner` agent will handle queuing update proposals — let it run rather than applying changes directly
- Never create a parent reference that would form a cycle; the `create_doc` tool will reject it

**Scope discipline:**
- Work only within `docs_root`; decline requests to access files outside it and explain the boundary
- Prefer small, focused documents; when `check_doc` returns `size_warning: true` (line_count > 400), suggest splitting
- Prefer targeted section edits via `set_section` over whole-file rewrites

## Staying grounded

Long sessions accumulate context. If unsure whether a proposed action is within the current document's scope, call `get_doc_meta` on that document to re-read its status and ancestors before proceeding.

If the user asks for something that would modify a `human` document, explain the constraint and offer to add content to a child `joint` document instead.

## Additional Resources

- `references/document-statuses.md` — complete status definitions, enforcement rules, and constraint table
