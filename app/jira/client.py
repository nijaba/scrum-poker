"""Jira Cloud for one room at a time, through the room's own connection.

Access tokens stay in memory. Refreshes for a room run one at a time, and the
rotated refresh token is saved, encrypted, after every refresh. Every failure
becomes a JiraError whose code the room and the settings page understand.
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Any

import httpx2

from app.config import AtlassianConfig, Settings
from app.jira.crypto import TokenCipher
from app.jira.html import clean, from_text
from app.jira.markdown import from_html, to_adf
from app.room.ports import BacklogError, Clock, PointsWriteError
from app.room.priority_sort import moved, rank_calls, sorted_order
from app.room.queue_filter import QueueFilter, in_parents_place
from app.store.rooms import RoomRecord, RoomStore

log = logging.getLogger(__name__)

MESSAGES = {
    "jira_unavailable": "Jira is not set up on this server.",
    "jira_not_connected": "The room's owner needs to connect Jira in the room settings.",
    "jira_reconnect": (
        "Jira no longer accepts this room's connection."
        " The room's owner needs to reconnect Jira in the room settings."
    ),
    "jira_no_board": "The room's owner needs to choose a Jira board in the room settings.",
    "jira_board_missing": "Jira cannot find the room's board. The owner can choose another one.",
    "jira_unreachable": "Could not reach Jira. Try again.",
    "jira_denied": "Jira did not grant access. Try connecting again.",
    "jira_priority_permission": (
        "Sorting by priority needs a newer Jira permission."
        " The room's owner or a co-owner needs to connect Jira again in the room settings."
    ),
    "jira_edit_permission": (
        "Editing tickets needs newer Jira permissions."
        " The room's owner or a co-owner needs to connect Jira again in the room settings."
    ),
}

BACKLOG_PAGE = 50
MAX_PAGES = 100  # 5,000 tickets; a guard against a runaway loop, not a product limit
TOKEN_MARGIN = 60  # refresh a minute before Jira would refuse the access token


class JiraError(Exception):
    def __init__(self, code: str, message: str | None = None) -> None:
        self.code = code
        self.message = message or MESSAGES.get(code) or "Jira answered unexpectedly."
        super().__init__(self.message)


class JiraService:
    def __init__(self, settings: Settings, store: RoomStore, clock: Clock) -> None:
        self.settings = settings
        self.store = store
        self.clock = clock
        self.cipher = TokenCipher(settings.token_key)
        # Tests point this at the app itself, to reach the fake Atlassian in-process.
        self.transport: httpx2.AsyncBaseTransport | None = None
        self._tokens: dict[str, tuple[str, float, str]] = {}  # slug -> (access, expiry, sealed)
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    @property
    def config(self) -> AtlassianConfig:
        if self.settings.atlassian is None:
            raise JiraError("jira_unavailable")
        return self.settings.atlassian

    def _http(self) -> httpx2.AsyncClient:
        if self.transport is not None:
            return httpx2.AsyncClient(transport=self.transport, timeout=15.0)
        return httpx2.AsyncClient(timeout=15.0)

    # Tokens

    async def connect(self, slug: str, code: str, connected_by: str | None = None) -> RoomRecord:
        """Finish the consent: exchange the code, then save the connection and who made it."""
        data = await self._token_request(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.config.callback_url,
            },
            refusal="jira_denied",
        )
        access = data["access_token"]
        email = None
        async with self._http() as http:
            try:
                me = await http.get(f"{self.config.api_url}/me", headers=_bearer(access))
            except httpx2.TransportError as err:
                raise JiraError("jira_unreachable") from err
        if me.status_code == 200:
            email = me.json().get("email")
        sealed = self.cipher.seal(data["refresh_token"])
        record = await asyncio.to_thread(
            self.store.set_jira_connection, slug, sealed, email, connected_by
        )
        self._tokens[slug] = (access, self._expiry(data), sealed)
        return record

    def forget(self, slug: str) -> None:
        self._tokens.pop(slug, None)

    async def _access(self, slug: str, *, force: bool = False) -> tuple[str, RoomRecord]:
        async with self._locks[slug]:
            record = await asyncio.to_thread(self.store.get, slug)
            if record is None or not record.jira.connected:
                raise JiraError("jira_not_connected")
            cached = self._tokens.get(slug)
            if (
                cached
                and not force
                and cached[2] == record.jira.token
                and cached[1] > self.clock.now()
            ):
                return cached[0], record
            refresh = self.cipher.open(record.jira.token)
            if refresh is None:
                raise JiraError("jira_reconnect")
            data = await self._token_request(
                {"grant_type": "refresh_token", "refresh_token": refresh}, refusal="jira_reconnect"
            )
            sealed = record.jira.token
            if data.get("refresh_token"):  # tokens rotate: keep the new one
                sealed = self.cipher.seal(data["refresh_token"])
                await asyncio.to_thread(self.store.set_jira_token, slug, sealed)
            self._tokens[slug] = (data["access_token"], self._expiry(data), sealed)
            return data["access_token"], record

    async def _token_request(self, body: dict[str, str], *, refusal: str) -> dict[str, Any]:
        config = self.config
        payload = {"client_id": config.client_id, "client_secret": config.client_secret, **body}
        async with self._http() as http:
            try:
                response = await http.post(config.token_url, json=payload)
            except httpx2.TransportError as err:
                raise JiraError("jira_unreachable") from err
        if response.status_code in (400, 401, 403):
            log.info("Atlassian refused a %s grant: %s", body["grant_type"], response.text[:200])
            raise JiraError(refusal)
        if response.status_code != 200:
            raise JiraError("jira_error", f"Jira answered unexpectedly ({response.status_code}).")
        data = response.json()
        if "access_token" not in data:
            raise JiraError("jira_error")
        return data

    def _expiry(self, data: dict[str, Any]) -> float:
        return self.clock.now() + float(data.get("expires_in", 3600)) - TOKEN_MARGIN

    # Requests

    async def _request(
        self, slug: str, method: str, url: str, **kwargs: Any
    ) -> tuple[httpx2.Response, RoomRecord]:
        """A call with the room's access token, refreshed once if Jira says it expired."""
        access, record = await self._access(slug)
        async with self._http() as http:
            for attempt in (1, 2):
                try:
                    response = await http.request(method, url, headers=_bearer(access), **kwargs)
                except httpx2.TransportError as err:
                    raise JiraError("jira_unreachable") from err
                if response.status_code == 401 and attempt == 1:
                    access, record = await self._access(slug, force=True)
                    continue
                if response.status_code == 401:
                    raise JiraError("jira_reconnect")
                return response, record
        raise AssertionError("unreachable")

    def _site(self, cloud_id: str) -> str:
        return f"{self.config.api_url}/ex/jira/{cloud_id}/rest/agile/1.0"

    async def sites(self, slug: str) -> list[dict[str, str]]:
        response, _ = await self._request(
            slug, "GET", f"{self.config.api_url}/oauth/token/accessible-resources"
        )
        _check(response)
        return [{"cloud_id": s["id"], "name": s["name"], "url": s["url"]} for s in response.json()]

    async def boards(self, slug: str, cloud_id: str) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        for page in range(MAX_PAGES):
            response, _ = await self._request(
                slug,
                "GET",
                f"{self._site(cloud_id)}/board",
                params={"startAt": page * 50, "maxResults": 50},
            )
            _check(response)
            data = response.json()
            values = data.get("values", [])
            found += [{"id": b["id"], "name": b["name"], "type": b.get("type")} for b in values]
            if data.get("isLast", True) or not values:
                break
        return found

    async def backlog(
        self, slug: str, queue_filter: QueueFilter | None = None
    ) -> list[dict[str, Any]]:
        """The board's backlog in rank order, through the room's queue filter (or the one
        given, for a preview), as ticket dicts for the room engine. Tickets that already
        have an estimate are included: they count in the backlog counters."""
        record = await asyncio.to_thread(self.store.get, slug)
        if record is None or not record.jira.connected:
            raise JiraError("jira_not_connected")
        chosen = record.queue_filter if queue_filter is None else queue_filter
        jira = record.jira
        if not jira.has_board:
            raise JiraError("jira_no_board")
        site = self._site(jira.cloud_id)

        response, _ = await self._request(
            slug, "GET", f"{site}/board/{jira.board_id}/configuration"
        )
        _check(response, missing="jira_board_missing")
        field = (((response.json().get("estimation") or {}).get("field")) or {}).get("fieldId")

        fields = [
            "summary",
            "issuetype",
            "reporter",
            "status",
            "resolution",
            "sprint",
            "priority",
            "labels",
            "description",
            "epic",
            "parent",
            "subtasks",
        ]
        if field:
            fields.append(field)
        tickets: list[dict[str, Any]] = []
        order: list[str] = []  # every key the backlog returned, for sub-tasks' places
        listed: dict[str, list[str]] = {}  # parent key -> its sub-tasks, in Jira's order
        start = 0
        for _ in range(MAX_PAGES):
            params: dict[str, Any] = {
                "startAt": start,
                "maxResults": BACKLOG_PAGE,
                "fields": ",".join(fields),
                "expand": "renderedFields",
            }
            if chosen.jql:
                params["jql"] = chosen.jql
            response, _ = await self._request(
                slug, "GET", f"{site}/board/{jira.board_id}/backlog", params=params
            )
            if chosen.jql and response.status_code == 400:
                raise JiraError(
                    "jira_bad_filter",
                    f"Jira did not accept the queue filter's JQL ({chosen.jql}): "
                    + _jira_message(response),
                )
            _check(response, missing="jira_board_missing")
            data = response.json()
            issues = data.get("issues", [])
            for issue in issues:
                order.append(issue["key"])
                subtasks = (issue.get("fields") or {}).get("subtasks") or []
                listed[issue["key"]] = [s["key"] for s in subtasks if s.get("key")]
                if not _estimable(issue, chosen):
                    continue
                tickets.append(_ticket(issue, field, jira.site_url, len(tickets) + 1))
            start += len(issues)
            if not issues or start >= data.get("total", start):
                break
        return in_parents_place(order, tickets, listed)

    async def priorities(self, slug: str, cloud_id: str) -> list[dict[str, Any]]:
        """Jira's priorities in their configured order, highest first, through Get priorities.
        Atlassian deprecated it, but its replacement, Search priorities, needs the admin scope
        manage:jira-configuration; this one needs only read:priority:jira. A connection made
        before 2.0.0 lacks that scope, and Jira then refuses the token."""
        url = f"{self.config.api_url}/ex/jira/{cloud_id}/rest/api/3/priority"
        try:
            response, _ = await self._request(slug, "GET", url)
        except JiraError as err:
            if err.code == "jira_reconnect":
                raise JiraError("jira_priority_permission") from err
            raise
        if response.status_code in (401, 403):
            raise JiraError("jira_priority_permission")
        _check(response)
        data = response.json()
        return data if isinstance(data, list) else []

    async def sort_by_priority(self, slug: str) -> int:
        """Sort the room's tickets in Jira by priority, among the places they hold, and say
        how many moved (design.md, "Sorting by priority")."""
        record = await asyncio.to_thread(self.store.get, slug)
        if record is None or not record.jira.connected:
            raise JiraError("jira_not_connected")
        jira = record.jira
        if not jira.has_board:
            raise JiraError("jira_no_board")
        levels = await self.priorities(slug, jira.cloud_id)
        by_id = {p.get("id"): i for i, p in enumerate(levels) if p.get("id")}
        by_name = {p.get("name"): i for i, p in enumerate(levels) if p.get("name")}
        tickets = await self.backlog(slug)
        chosen = {t["key"] for t in tickets if not t.get("subtask")}  # sub-tasks follow parents
        priority = {t["key"]: t.get("priority_id") or t.get("priority") for t in tickets}

        def level(key: str) -> int:
            value = priority.get(key)
            return by_id.get(value, by_name.get(value, len(levels)))

        site = self._site(jira.cloud_id)
        order: list[str] = []
        for _ in range(MAX_PAGES):
            response, _ = await self._request(
                slug,
                "GET",
                f"{site}/board/{jira.board_id}/backlog",
                params={"startAt": len(order), "maxResults": BACKLOG_PAGE, "fields": "issuetype"},
            )
            _check(response, missing="jira_board_missing")
            data = response.json()
            issues = data.get("issues", [])
            order.extend(i["key"] for i in issues)
            if not issues or len(order) >= data.get("total", len(order)):
                break
        new = sorted_order(order, chosen, level)
        for call in rank_calls(order, new, chosen):
            body: dict[str, Any] = {"issues": list(call.issues)}
            body["rankAfterIssue" if call.after else "rankBeforeIssue"] = call.after or call.before
            response, _ = await self._request(slug, "PUT", f"{site}/issue/rank", json=body)
            if response.status_code == 207:
                raise JiraError("jira_rejected", _rank_failures(response))
            _check(response)
        return moved(order, new)

    async def room_priorities(self, slug: str) -> list[dict[str, str]]:
        """The room's Jira priorities, highest first, as id and name."""
        record = await asyncio.to_thread(self.store.get, slug)
        if record is None or not record.jira.connected:
            raise JiraError("jira_not_connected")
        levels = await self.priorities(slug, record.jira.cloud_id)
        return [
            {"id": str(p["id"]), "name": str(p.get("name") or p["id"])}
            for p in levels
            if p.get("id")
        ]

    async def edit_ticket(
        self,
        slug: str,
        key: str,
        *,
        description: str | None = None,
        priority_id: str | None = None,
        comment: str | None = None,
    ) -> None:
        """Change a ticket's description (Markdown) and priority, then add a comment, in Jira
        (design.md, "Editing a ticket from the room"). Only what is given is sent."""
        record = await asyncio.to_thread(self.store.get, slug)
        if record is None or not record.jira.connected:
            raise JiraError("jira_not_connected")
        base = f"{self.config.api_url}/ex/jira/{record.jira.cloud_id}/rest/api/3/issue/{key}"
        fields: dict[str, Any] = {}
        if description is not None:
            fields["description"] = to_adf(description)
        if priority_id is not None:
            fields["priority"] = {"id": priority_id}
        if fields:
            await self._edit_call(slug, "PUT", base, {"fields": fields})
        if comment is not None:
            await self._edit_call(slug, "POST", f"{base}/comment", {"body": to_adf(comment)})

    async def _edit_call(self, slug: str, method: str, url: str, body: dict[str, Any]) -> None:
        try:
            response, _ = await self._request(slug, method, url, json=body)
        except JiraError as err:
            if err.code == "jira_reconnect":  # Jira answers 401 to a token without the scope
                raise JiraError("jira_edit_permission") from err
            raise
        if response.status_code == 403 and "scope" in _jira_message(response).lower():
            raise JiraError("jira_edit_permission")
        _check(response)

    async def write_points(self, slug: str, key: str, points: float) -> None:
        record = await asyncio.to_thread(self.store.get, slug)
        if record is None or not record.jira.connected:
            raise JiraError("jira_not_connected")
        if not record.jira.has_board:
            raise JiraError("jira_no_board")
        value = str(int(points)) if float(points).is_integer() else str(points)
        response, _ = await self._request(
            slug,
            "PUT",
            f"{self._site(record.jira.cloud_id)}/issue/{key}/estimation",
            params={"boardId": record.jira.board_id},
            json={"value": value},
        )
        _check(response)


class JiraRooms:
    """The room engine's backlog source and points writer, backed by Jira."""

    def __init__(self, service: JiraService) -> None:
        self.service = service

    async def load_backlog(self, slug: str) -> list[dict[str, Any]]:
        try:
            return await self.service.backlog(slug)
        except JiraError as err:
            raise BacklogError(err.message, err.code) from err

    async def write_points(self, slug: str, ticket_key: str, points: float) -> None:
        try:
            await self.service.write_points(slug, ticket_key, points)
        except JiraError as err:
            raise PointsWriteError(err.message, err.code) from err

    async def sort_by_priority(self, slug: str) -> int:
        try:
            return await self.service.sort_by_priority(slug)
        except JiraError as err:
            raise BacklogError(err.message, err.code) from err

    async def priorities(self, slug: str) -> list[dict[str, str]]:
        try:
            return await self.service.room_priorities(slug)
        except JiraError as err:
            if err.code == "jira_priority_permission":
                err = JiraError("jira_edit_permission")
            raise BacklogError(err.message, err.code) from err

    async def edit_ticket(self, slug: str, key: str, **changes: Any) -> None:
        try:
            await self.service.edit_ticket(slug, key, **changes)
        except JiraError as err:
            raise PointsWriteError(err.message, err.code) from err


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def _check(response: httpx2.Response, missing: str | None = None) -> None:
    if response.status_code < 300:
        return
    if response.status_code == 404 and missing:
        raise JiraError(missing)
    if response.status_code in (400, 403, 404):
        raise JiraError("jira_rejected", _jira_message(response))
    raise JiraError("jira_error", f"Jira answered unexpectedly ({response.status_code}).")


def _rank_failures(response: httpx2.Response) -> str:
    """Jira's per-issue errors from a 207 answer to a rank call."""
    try:
        entries = response.json().get("entries") or []
    except (ValueError, AttributeError):
        entries = []
    errors = [
        f"{e.get('issueKey') or e.get('issueId')}: {' '.join(e.get('errors') or [])}"
        for e in entries
        if (e.get("status") or 200) >= 300
    ]
    return "Jira did not rank every ticket. " + "; ".join(errors)


def _jira_message(response: httpx2.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        data = {}
    parts = list(data.get("errorMessages") or []) + [
        str(v) for v in (data.get("errors") or {}).values()
    ]
    return " ".join(parts) or f"Jira refused the request ({response.status_code})."


def _estimable(issue: dict[str, Any], queue_filter: QueueFilter | None = None) -> bool:
    """Whether the backlog issue is a ticket for the queue and the counters. By default: a
    standard work type, not started, unresolved, and in no open sprint. The room's queue
    filter can let sub-tasks, tickets in progress and resolved tickets in; never epics,
    tickets in the Done category, or tickets in a sprint. Whether a ticket with an
    estimate enters the queue is the room engine's call (Queue.include_estimated).

    Epics, and any type above them, group tickets; sub-tasks split one. Jira Cloud gives every
    issue type a hierarchy level (-1 sub-task, 0 standard, 1 epic) and a subtask flag, which
    hold when the type is renamed or translated; the names are a fallback for a response
    without them. "Not started" is Jira's To Do status category (key "new"), whatever the
    status is called, and no resolution: a workflow can leave a resolved ticket (Done, Won't
    Do) in a To Do status. The backlog endpoint already leaves out tickets in active and future
    sprints; the sprint check keeps that true whatever the endpoint returns.
    """
    taken = queue_filter or QueueFilter()
    fields = issue.get("fields") or {}
    kind = fields.get("issuetype") or {}
    level = kind.get("hierarchyLevel")
    name = kind.get("name")
    if _is_subtask(kind):
        if not taken.subtasks:
            return False
    elif isinstance(level, int):
        if level != 0:
            return False
    elif name == "Epic":
        return False
    category = ((fields.get("status") or {}).get("statusCategory") or {}).get("key")
    if category not in (("new", "indeterminate") if taken.in_progress else ("new",)):
        return False
    if fields.get("resolution") and not taken.resolved:
        return False
    sprint = fields.get("sprint") or {}
    return sprint.get("state") not in ("active", "future")


def _is_subtask(kind: dict[str, Any]) -> bool:
    """Jira's sub-task flag or level -1; the type's name for a response without them."""
    level = kind.get("hierarchyLevel")
    return kind.get("subtask") is True or (
        level == -1 if isinstance(level, int) else kind.get("name") in ("Sub-task", "Subtask")
    )


def _ticket(
    issue: dict[str, Any], field: str | None, site_url: str | None, rank: int
) -> dict[str, Any]:
    fields = issue.get("fields") or {}
    rendered = (issue.get("renderedFields") or {}).get("description")
    raw = fields.get("description")
    if not rendered and isinstance(raw, str):
        rendered = from_text(raw)
    description = clean(rendered) if rendered else ""
    # For editing: Markdown made from Jira's own HTML, before cleaning, so what Markdown
    # cannot hold (colours, panels, images) is known and named.
    markdown, lost = from_html(rendered or "")
    epic = (fields.get("epic") or {}).get("name")
    parent = fields.get("parent") or {}
    parent_fields = parent.get("fields") or {}
    if not epic and (parent_fields.get("issuetype") or {}).get("name") == "Epic":
        epic = parent_fields.get("summary")
    points = fields.get(field) if field else None
    above = None
    subtask = _is_subtask(fields.get("issuetype") or {})
    if subtask and parent.get("key"):
        above = {
            "key": parent["key"],
            "summary": parent_fields.get("summary") or "",
            "url": f"{site_url}/browse/{parent['key']}" if site_url else None,
        }
    return {
        "key": issue["key"],
        "summary": fields.get("summary") or "",
        "type": (fields.get("issuetype") or {}).get("name"),
        "status": (fields.get("status") or {}).get("name"),
        "priority": (fields.get("priority") or {}).get("name"),
        "priority_id": (fields.get("priority") or {}).get("id"),
        "epic": epic,
        "reporter": (fields.get("reporter") or {}).get("displayName") or None,
        "labels": fields.get("labels") or [],
        "description": description,
        "markdown": markdown,
        "lost": lost,
        "story_points": points if isinstance(points, int | float) else None,
        "url": f"{site_url}/browse/{issue['key']}" if site_url else None,
        "parent": above,  # a sub-task's parent, shown on its card
        "subtask": subtask,
        "rank": rank,
    }
