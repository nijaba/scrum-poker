"""A room's queue filter: which backlog tickets its sessions walk through.

The default is the long-standing rule: standard work types in Jira's To Do status
category, with no resolution and no estimate. The owner can widen it, or narrow
the backlog with extra JQL. See design.md, "Queue filter".
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

MAX_JQL = 500
TOGGLES = ("subtasks", "in_progress", "resolved", "estimated")


class FilterError(ValueError):
    """The filter cannot be used. The message says why."""


@dataclass(frozen=True)
class QueueFilter:
    subtasks: bool = False  # sub-tasks join; epics never do
    in_progress: bool = False  # Jira's In Progress status category joins To Do
    resolved: bool = False  # tickets with a resolution join
    estimated: bool = False  # tickets that already have an estimate join, to re-estimate
    jql: str = ""  # narrows the backlog, through the endpoint's jql parameter

    @property
    def is_default(self) -> bool:
        return self == QueueFilter()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_dict(data: Any) -> QueueFilter:
        """Read a filter from JSON. Missing fields take the default."""
        if not isinstance(data, dict):
            raise FilterError("The queue filter is an object.")
        unknown = set(data) - {*TOGGLES, "jql"}
        if unknown:
            raise FilterError(f"Unknown queue filter fields: {', '.join(sorted(unknown))}.")
        for name in TOGGLES:
            if name in data and not isinstance(data[name], bool):
                raise FilterError(f"The queue filter's {name} is true or false.")
        jql = data.get("jql", "")
        if not isinstance(jql, str):
            raise FilterError("The queue filter's JQL is text.")
        jql = jql.strip()
        if len(jql) > MAX_JQL:
            raise FilterError(f"The queue filter's JQL is at most {MAX_JQL} characters.")
        return QueueFilter(**{name: data.get(name, False) for name in TOGGLES}, jql=jql)


def in_parents_place(
    order: list[str], taken: list[dict[str, Any]], listed: dict[str, list[str]]
) -> list[dict[str, Any]]:
    """Put sub-tasks where their parent stands, in place of it (design.md, "Sub-tasks in
    place of their parent"), and number the ranks again.

    `order` is every key the backlog returned, in rank order; `taken` the tickets the filter
    took, in that order, a sub-task's `parent` naming its parent's key; `listed` each parent's
    sub-task keys in the order Jira lists them on it. A parent with taken sub-tasks gives way to
    them, whether or not the filter took it; a sub-task whose parent is not in `order` keeps its
    own place. Without sub-tasks this changes nothing but the ranks.
    """
    present = set(order)
    children: dict[str, list[dict[str, Any]]] = {}
    for ticket in taken:
        parent = (ticket.get("parent") or {}).get("key")
        if parent in present:
            children.setdefault(parent, []).append(ticket)
    for parent, subs in children.items():
        place = {key: i for i, key in enumerate(listed.get(parent) or [])}
        subs.sort(key=lambda t: place.get(t["key"], len(place)))  # stable: unlisted keep order
    placed = {t["key"] for subs in children.values() for t in subs}
    by_key = {t["key"]: t for t in taken}
    arranged: list[dict[str, Any]] = []
    for key in order:
        if key in children:
            arranged.extend(children[key])
        elif key in by_key and key not in placed:
            arranged.append(by_key[key])
    return [{**t, "rank": i} for i, t in enumerate(arranged, start=1)]
