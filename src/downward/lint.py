from __future__ import annotations
import re
from dataclasses import dataclass
from .config import Config


@dataclass
class LintIssue:
    line: int
    rule: str
    message: str


_BARE_URL_RE = re.compile(r"https?://\S+")
_LIST_MARKER_RE = re.compile(r"^(\s*)[\*\+] ")
_TABLE_RE = re.compile(r"^\s*\|.+\|\s*$")
_HEADING_RE = re.compile(r"^#{1,6} ")


def check_lint(body: str, config: Config) -> list[LintIssue]:
    issues: list[LintIssue] = []
    lines = body.split("\n")

    for i, line in enumerate(lines):
        n = i + 1

        if len(line) > config.max_line_length:
            issues.append(LintIssue(n, "max-line-length",
                f"Line is {len(line)} chars (max {config.max_line_length})"))

        if line != line.rstrip():
            issues.append(LintIssue(n, "trailing-whitespace", "Trailing whitespace"))

        if _LIST_MARKER_RE.match(line):
            issues.append(LintIssue(n, "list-marker",
                f"Use '{config.list_marker}' for list items, not '*' or '+'"))

        if _TABLE_RE.match(line):
            issues.append(LintIssue(n, "no-tables", "Markdown tables are not allowed"))

        for m in _BARE_URL_RE.finditer(line):
            start = m.start()
            # Allow URLs inside ()  or after ]( — i.e. markdown link targets
            if start > 0 and line[start - 1] in ("(", '"', "'"):
                continue
            issues.append(LintIssue(n, "bare-url",
                f"Bare URL — use [text]({m.group()}) format"))

    # Blank lines before/after headings
    for i, line in enumerate(lines):
        if not _HEADING_RE.match(line):
            continue
        n = i + 1
        # First line of body never needs a preceding blank
        if i > 0 and lines[i - 1].strip() != "":
            issues.append(LintIssue(n, "heading-spacing", "Missing blank line before heading"))
        if i < len(lines) - 1 and lines[i + 1].strip() != "":
            issues.append(LintIssue(n, "heading-spacing", "Missing blank line after heading"))

    return issues
