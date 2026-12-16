"""An in-memory stand-in for Jira, for room-engine tests that do not need HTTP.

It serves one backlog to every room and records point writes. It can be told to
fail, so tests can check that a room stays on its ticket until a write is accepted.
The HTTP-level fake, with OAuth and the Jira endpoints, is app.jira.fake_atlassian.
"""

from __future__ import annotations

import copy
import html
from typing import Any

from app.jira.markdown import from_html, to_html
from app.room.ports import PointsWriteError

PRIORITIES = [
    {"id": str(i), "name": name}
    for i, name in enumerate(("Highest", "High", "Medium", "Low", "Lowest"), start=1)
]


class FakeJira:
    def __init__(self, backlog: list[dict[str, Any]] | None = None) -> None:
        self.backlog = copy.deepcopy(backlog or [])
        for ticket in self.backlog:  # descriptions reach the room as HTML, as from Jira
            rendered = ticket.pop("rendered", None)  # Jira's own HTML, formatting and all
            if rendered is None:
                rendered = f"<p>{html.escape(ticket.get('description') or '')}</p>"
            ticket["description"] = rendered
            ticket["markdown"], ticket["lost"] = from_html(rendered)
        self.writes: list[tuple[str, float]] = []
        self.edits: list[tuple[str, dict[str, Any]]] = []  # (key, what was sent)
        self.fail_with: str | None = None
        self.fail_code = "write_failed"

    async def load_backlog(self, slug: str) -> list[dict[str, Any]]:
        return copy.deepcopy(self.backlog)

    async def write_points(self, slug: str, ticket_key: str, points: float) -> None:
        if self.fail_with:
            raise PointsWriteError(self.fail_with, self.fail_code)
        self.writes.append((ticket_key, points))
        for ticket in self.backlog:
            if ticket["key"] == ticket_key:
                ticket["story_points"] = points

    async def priorities(self, slug: str) -> list[dict[str, str]]:
        return copy.deepcopy(PRIORITIES)

    async def edit_ticket(self, slug: str, key: str, **changes: Any) -> None:
        if self.fail_with:
            raise PointsWriteError(self.fail_with, self.fail_code)
        sent = {name: value for name, value in changes.items() if value is not None}
        self.edits.append((key, sent))
        names = {p["id"]: p["name"] for p in PRIORITIES}
        for ticket in self.backlog:
            if ticket["key"] != key:
                continue
            if "description" in sent:
                ticket["description"] = to_html(sent["description"])
                ticket["markdown"], ticket["lost"] = sent["description"], []
            if "priority_id" in sent:
                ticket["priority_id"] = sent["priority_id"]
                ticket["priority"] = names.get(sent["priority_id"])
