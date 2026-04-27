#!/bin/bash
# Fires after Write or Edit tool use. If a markdown file inside a downward
# project was modified, emits a systemMessage instructing Claude to run
# the three validation agents on the changed file.
set -euo pipefail

input=$(cat)
file_path=$(echo "$input" | jq -r '.tool_input.file_path // ""')

# Only process markdown files
if [[ "$file_path" != *.md ]]; then
  exit 0
fi

# Only process if this is a downward project
project_dir="${CLAUDE_PROJECT_DIR:-$PWD}"
if [[ ! -f "$project_dir/.downward/config.md" ]]; then
  exit 0
fi

# Skip the .downward meta files themselves
if [[ "$file_path" == *"/.downward/"* ]]; then
  exit 0
fi

# Emit a system message that will be injected into Claude's context.
# Claude will see this after the tool result and act on it.
printf '{"systemMessage": "Downward: markdown file modified: %s — use doc-checker, propagation-planner, and expansion-planner agents on this file (pass the path as shown above)."}\n' "$file_path"
