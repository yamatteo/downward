---
name: downward-init
description: This skill should be used when the user runs "/downward:init", asks to "initialize a downward project", "set up downward documentation", "set up docs", "create a downward project", "bootstrap a downward project", or "start a new documentation hierarchy". Guides Claude through the full initialization of a structured documentation project.
version: 0.1.0
---

# downward:init

Initialize a new downward documentation project in the current directory.

## What initialization creates

- `.downward/config.md` — project settings (gitignored)
- `.downward/queue.md` — proposal queue (gitignored)
- `<docs_root>/` — documentation root folder
- `<docs_root>/<root_doc>` — root document with `status: human`
- `.gitignore` entry for `.downward/`

## Initialization procedure

### Step 1 — Check for existing project

Check whether `.downward/config.md` already exists. If it does, warn the user and ask whether to reinitialize. Do not overwrite without confirmation.

### Step 2 — Collect settings and project name

Ask the user for the following. Show the default in brackets; accept Enter to use it.

| Setting | Default | Meaning |
|---------|---------|---------|
| Project name | (required) | Title for the root document (`# heading`) |
| `docs_root` | `docs` | Folder containing all documentation |
| `root_doc` | `ROOT.md` | Name of the root document |
| `max_line_length` | `80` | Max chars per line (lint rule) |
| `list_marker` | `-` | List bullet style (lint rule) |

All paths in the documentation are relative to `docs_root`. The MCP server enforces this boundary — no access outside `docs_root`.

### Step 3 — Create `.downward/config.md`

Write the file with YAML frontmatter using the collected values. See format in `references/config-format.md`.

### Step 4 — Create `.downward/queue.md`

Write an empty queue file:

```markdown
# Downward Queue

```

### Step 5 — Create the docs root and root document

Create `<docs_root>/` if it does not exist (if it exists with content, preserve what is there). Then create `<docs_root>/<root_doc>` using the project name from Step 2:

```markdown
---
last_update: <today's date, ISO 8601: YYYY-MM-DD>
status: human
---
# <project name>

(Write your project overview here. This is a human-status document:
the agent will read it but never modify it.)

```

The root document has no `parent` field — it is the root of the hierarchy.

### Step 6 — Update `.gitignore`

Append `.downward/` to `.gitignore` if not already present. Confirm this with the user first — they may want to share settings across a team, in which case skip this step.

### Step 7 — Confirm and summarize

Report what was created:

```
.downward/
  config.md   ← project settings
  queue.md    ← proposal queue (empty)
<docs_root>/
  <root_doc>  ← root document (status: human)
```

Remind the user that `status: human` documents are never modified by the agent. They should write the project overview, goals, and constraints directly in the root document.

## After initialization

Once initialized, three autonomous agents activate automatically whenever a markdown file is written or edited:

- `doc-checker` — validates heading structure, lint rules, and frontmatter
- `propagation-planner` — checks whether siblings and children need updates after a change
- `expansion-planner` — identifies thin or incomplete sections and proposes new content

All proposals from these agents go into the queue. Use `/downward:review` to process them one at a time. Use `/downward:status` to see the current state of the hierarchy.

## Additional Resources

- `references/config-format.md` — exact format of `.downward/config.md`
