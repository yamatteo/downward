# downward

A Claude Code plugin for structured, long-term human-agent collaboration through hierarchical documentation.

## Concept

**downward** maintains a web of small, human-readable markdown documents organized as a tree. Humans own the top levels (intent, goals, constraints); the agent populates the lower levels (details, proofs, implementations). Nothing changes without passing through a human-reviewed queue.

## Document hierarchy

Each document carries frontmatter declaring its position:

```yaml
---
parent: path/to/parent.md
last_update: 2026-04-25
status: human | joint | agent | external
---
# Document title
```

Status rules:
- `human` — written by hand; agent reads but never modifies
- `joint` — agent proposes changes, human reviews
- `agent` — fully agent-managed; max 2 levels below the nearest `joint` ancestor
- `external` — reference material; exempt from structure and lint rules

## Getting started

Run `/downward:init` in any project to initialize the documentation structure.

## Skills

- `/downward:init` — set up a new downward project
- `/downward:review` — step through the pending queue one item at a time
- `/downward:status` — show hierarchy overview and queue depth

## Requirements

- Python 3.14+
- [uv](https://docs.astral.sh/uv/)
