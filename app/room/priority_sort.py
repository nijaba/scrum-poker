"""Sorting a room's tickets by priority, among the places they hold (design.md, "Sorting by
priority"). Pure: the Jira adapter and the demo backlog do the moving.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

RANK_LIMIT = 50  # Jira ranks at most 50 issues per call


@dataclass(frozen=True)
class RankCall:
    """One `PUT /rest/agile/1.0/issue/rank`: `issues`, in order, go after `after` or, at the
    top of the backlog, before `before`."""

    issues: tuple[str, ...]
    after: str | None = None
    before: str | None = None


def sorted_order(order: list[str], chosen: set[str], level: Callable[[str], int]) -> list[str]:
    """The backlog with the chosen keys sorted by `level` (lower first; a stable sort, so rank
    order stays among equals) into the places chosen keys already hold. Other keys stay put."""
    places = [i for i, key in enumerate(order) if key in chosen]
    ranked = sorted((order[i] for i in places), key=level)
    result = list(order)
    for i, key in zip(places, ranked, strict=True):
        result[i] = key
    return result


def rank_calls(order: list[str], new: list[str], chosen: set[str]) -> list[RankCall]:
    """The calls that turn `order` into `new`, where only chosen keys move. Each run of chosen
    places goes after the issue just before it, or before the one just after it at the top; a
    run already in order is left alone."""
    calls: list[RankCall] = []
    i = 0
    while i < len(order):
        if order[i] not in chosen:
            i += 1
            continue
        start = i
        while i < len(order) and order[i] in chosen:
            i += 1
        wanted, current = new[start:i], order[start:i]
        if wanted == current:
            continue
        after = order[start - 1] if start > 0 else None
        before = order[i] if i < len(order) else None
        calls.extend(_chunks(wanted, after, before, current))
    return calls


def _chunks(
    wanted: list[str], after: str | None, before: str | None, current: list[str]
) -> list[RankCall]:
    calls: list[RankCall] = []
    if after is None and before is None:
        # The whole backlog is the room's: anchor on its first issue.
        if wanted[0] != current[0]:
            calls.append(RankCall((wanted[0],), before=current[0]))
        after, wanted = wanted[0], wanted[1:]
    for n in range(0, len(wanted), RANK_LIMIT):
        chunk = tuple(wanted[n : n + RANK_LIMIT])
        calls.append(RankCall(chunk, after=after) if after else RankCall(chunk, before=before))
        after = chunk[-1]
    return calls


def moved(order: list[str], new: list[str]) -> int:
    """How many keys changed place."""
    return sum(a != b for a, b in zip(order, new, strict=True))


def apply(order: list[str], calls: list[RankCall]) -> list[str]:
    """What Jira's backlog looks like after the calls, as Jira applies them. For the fake
    Jira and the tests."""
    result = list(order)
    for call in calls:
        result = [k for k in result if k not in call.issues]
        at = result.index(call.after) + 1 if call.after else result.index(call.before)
        result[at:at] = list(call.issues)
    return result
