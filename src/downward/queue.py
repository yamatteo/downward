from __future__ import annotations
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
from .config import Config


VALID_TYPES = {
    "consistency_fix",
    "propagation_update",
    "new_doc",
    "new_section",
    "lint_fix",
}

_HEADER = "# Downward Queue\n\n"


@dataclass
class QueueItem:
    id: str
    type: str
    target: str
    created: str
    created_by: str
    summary: str
    content: str


# Each item in queue.md is wrapped in:
#   <!-- BEGIN id:X type:Y target:Z created:W created_by:V -->
#   ...content...
#   <!-- END X -->
_BLOCK_RE = re.compile(
    r"<!--\s*BEGIN\s+(.+?)\s*-->(.*?)<!--\s*END\s+\S+\s*-->",
    re.DOTALL,
)
_ATTR_RE = re.compile(r"(\w+):(\S+)")
_SUMMARY_RE = re.compile(r"\*\*Summary:\*\*\s*(.+)")


def _parse_attrs(attrs_str: str) -> dict[str, str]:
    return dict(_ATTR_RE.findall(attrs_str))


def load_queue(config: Config) -> list[QueueItem]:
    if not config.queue_path.exists():
        return []
    text = config.queue_path.read_text()
    items = []
    for m in _BLOCK_RE.finditer(text):
        attrs = _parse_attrs(m.group(1))
        content = m.group(2).strip()
        summary_m = _SUMMARY_RE.search(content)
        items.append(QueueItem(
            id=attrs.get("id", ""),
            type=attrs.get("type", ""),
            target=attrs.get("target", ""),
            created=attrs.get("created", ""),
            created_by=attrs.get("created_by", ""),
            summary=summary_m.group(1).strip() if summary_m else "",
            content=content,
        ))
    return items


def _item_block(item: QueueItem) -> str:
    return (
        f"<!-- BEGIN id:{item.id} type:{item.type} target:{item.target} "
        f"created:{item.created} created_by:{item.created_by} -->\n\n"
        f"{item.content}\n\n"
        f"<!-- END {item.id} -->\n"
    )


def _save(items: list[QueueItem], config: Config) -> None:
    config.downward_dir.mkdir(exist_ok=True)
    config.queue_path.write_text(_HEADER + "\n".join(_item_block(i) for i in items))


def add_proposal(
    type: str,
    target: str,
    summary: str,
    content: str,
    created_by: str,
    config: Config,
) -> str:
    items = load_queue(config)
    item_id = str(uuid.uuid4())[:8]
    now = datetime.now().isoformat(timespec="seconds")
    full_content = f"## {type} — {target}\n\n**Summary:** {summary}\n\n{content}"
    items.append(QueueItem(
        id=item_id,
        type=type,
        target=target,
        created=now,
        created_by=created_by,
        summary=summary,
        content=full_content,
    ))
    _save(items, config)
    return item_id


def peek_next(config: Config) -> Optional[QueueItem]:
    items = load_queue(config)
    return items[0] if items else None


def pop_item(item_id: str, config: Config) -> bool:
    items = load_queue(config)
    new = [i for i in items if i.id != item_id]
    if len(new) == len(items):
        return False
    _save(new, config)
    return True


def defer_item(item_id: str, config: Config) -> bool:
    items = load_queue(config)
    target = next((i for i in items if i.id == item_id), None)
    if target is None:
        return False
    _save([i for i in items if i.id != item_id] + [target], config)
    return True


def list_items(config: Config) -> list[dict]:
    return [
        {
            "id": i.id,
            "type": i.type,
            "target": i.target,
            "summary": i.summary,
            "created": i.created,
            "created_by": i.created_by,
        }
        for i in load_queue(config)
    ]
