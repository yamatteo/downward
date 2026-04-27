# Document Status Reference

Every downward document declares a `status` field in its YAML frontmatter. Status governs who may modify the document and what rules apply.

## Status values

### `human`

Written and maintained entirely by hand. The agent reads it for context but **never proposes or applies modifications** to its content.

- Proposals targeting a `human` document must be dismissed.
- Lint and structure checks may be run silently but never queued.
- Only the project's top-level documents should carry this status.

### `joint`

The primary working status for most documentation. The human sets intent; the agent proposes changes via the queue; changes are applied only after human approval during `/downward:review`.

- All automated checks (doc-checker, expansion-planner, propagation-planner) run on `joint` documents.
- Proposals are queued and require human review before application.
- `set_section` and `create_doc` operate on `joint` documents.

### `agent`

Fully managed by the agent without requiring human approval for each change. Used for internal, technical, or derived documents — generated specifications, test plans, auto-synced glossaries.

**Depth constraint:** An `agent` document may not be more than **2 levels below the nearest `joint` ancestor** in the hierarchy. This prevents the agent from accumulating an unchecked sub-hierarchy too far from human oversight. The `create_doc` MCP tool enforces this constraint and will return an error if violated.

### `external`

Reference material imported or linked from outside the project. Not edited by the agent or the human. Exempt from structure rules, lint checks, and size limits.

- `check_doc` returns no `heading_errors` or `lint_issues` for external documents.
- `set_section` is blocked on external documents.
- External documents may appear anywhere in the hierarchy but are read-only.

## Hierarchy constraints summary

| Status | Agent may read | Agent may propose | Agent may apply directly | Checks run |
|--------|---------------|-------------------|--------------------------|------------|
| human | yes | no | no | no |
| joint | yes | yes (via queue) | no | yes |
| agent | yes | yes (via queue or directly) | yes | yes |
| external | yes | no | no | no |

## Frontmatter example

```yaml
---
parent: goals/acceptance-criteria.md
last_update: 2026-04-25
status: joint
---
# Feature: Authentication
```
