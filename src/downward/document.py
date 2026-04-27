from __future__ import annotations
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional
import frontmatter


VALID_STATUSES = {"human", "joint", "agent", "external"}


@dataclass
class DocMeta:
    path: Path
    title: str
    parent: Optional[str]
    last_update: Optional[str]
    status: str


@dataclass
class Section:
    level: int
    title: str
    start_line: int  # 0-indexed line of the heading
    end_line: int    # exclusive end, 0-indexed
    index: int       # 0-based among same-level sections


def load_doc(path: Path) -> tuple[dict, str]:
    post = frontmatter.load(str(path))
    return post.metadata, post.content


def save_doc(path: Path, meta: dict, body: str) -> None:
    post = frontmatter.Post(body, **meta)
    path.write_text(frontmatter.dumps(post))


def get_title(body: str) -> Optional[str]:
    for line in body.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return None


def get_doc_meta(path: Path) -> DocMeta:
    meta, body = load_doc(path)
    return DocMeta(
        path=path,
        title=get_title(body) or path.stem,
        parent=meta.get("parent"),
        last_update=meta.get("last_update"),
        status=meta.get("status", "joint"),
    )


def parse_sections(body: str) -> list[Section]:
    """Parse ## and ### headings into Section objects."""
    lines = body.split("\n")
    sections: list[Section] = []
    level_counts: dict[int, int] = {2: 0, 3: 0}

    i = 0
    while i < len(lines):
        m = re.match(r"^(#{2,3}) (.+)", lines[i])
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            start = i
            j = i + 1
            while j < len(lines):
                if re.match(r"^#{1," + str(level) + r"} ", lines[j]):
                    break
                j += 1
            idx = level_counts.get(level, 0)
            level_counts[level] = idx + 1
            sections.append(Section(level=level, title=title, start_line=start, end_line=j, index=idx))
        i += 1

    return sections


def find_section(body: str, heading: str) -> Optional[Section]:
    """
    Find a section by:
    - "level:index" e.g. "2:0" for first ## section
    - heading text e.g. "## Section name" or "Section name"
    """
    sections = parse_sections(body)

    m = re.match(r"^(\d+):(\d+)$", heading.strip())
    if m:
        level, idx = int(m.group(1)), int(m.group(2))
        return next((s for s in sections if s.level == level and s.index == idx), None)

    clean = re.sub(r"^#{1,6}\s*", "", heading).strip().lower()
    return next((s for s in sections if s.title.lower() == clean), None)


def get_section_content(path: Path, heading: str) -> Optional[str]:
    _, body = load_doc(path)
    section = find_section(body, heading)
    if section is None:
        return None
    lines = body.split("\n")
    return "\n".join(lines[section.start_line : section.end_line])


def set_section_content(path: Path, heading: str, new_content: str) -> bool:
    meta, body = load_doc(path)
    section = find_section(body, heading)
    if section is None:
        return False
    lines = body.split("\n")
    new_lines = (
        lines[: section.start_line]
        + new_content.rstrip("\n").split("\n")
        + [""]
        + lines[section.end_line :]
    )
    save_doc(path, meta, "\n".join(new_lines))
    return True


def validate_heading_structure(body: str) -> list[str]:
    errors: list[str] = []
    lines = body.split("\n")
    h1_count = 0
    prev_level = 0

    for i, line in enumerate(lines, 1):
        m = re.match(r"^(#{1,3}) ", line)
        if m:
            level = len(m.group(1))
            if level == 1:
                h1_count += 1
                if h1_count > 1:
                    errors.append(f"Line {i}: multiple # headings (only one allowed)")
            if prev_level > 0 and level > prev_level + 1:
                errors.append(
                    f"Line {i}: heading jumps from level {prev_level} to {level}"
                )
            prev_level = level

    if h1_count == 0:
        errors.append("No # title heading found")

    return errors


def create_doc_skeleton(title: str, parent: str, status: str) -> str:
    today = date.today().isoformat()
    return (
        f"---\n"
        f"parent: {parent}\n"
        f"last_update: {today}\n"
        f"status: {status}\n"
        f"---\n"
        f"# {title}\n\n"
        f"(TODO: introduce what this document covers)\n\n"
        f"## Overview\n\n"
        f"(TODO: main concepts and scope)\n\n"
    )
