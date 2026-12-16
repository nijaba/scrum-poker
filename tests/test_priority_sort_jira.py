# ruff: noqa: F811  (the Jira fixtures are imported from test_jira)
"""Sorting a room's tickets by priority in Jira: cases SP-02 to SP-04 (Integration)."""

from app.jira.fake_atlassian import _issue
from app.room.queue_filter import QueueFilter
from tests.identities import open_ws
from tests.test_jira import (  # noqa: F401  (fixtures)
    ROOM,
    atlassian,
    connect,
    facilitator,
    japp,
    jclient,
    jira_settings,
    ready,
    state,
    until_type,
)

SORTED = [
    "SHOP-136", "SHOP-140", "SHOP-142", "SHOP-145",  # High
    "SHOP-131", "SHOP-134", "SHOP-138", "SHOP-143", "SHOP-147",  # Medium
    "SHOP-139", "SHOP-149", "SHOP-150",  # Low
]  # fmt: skip


def board_keys(atlassian):
    return [i["key"] for i in atlassian.boards[1]["issues"]]


def sort(ws):
    ws.send_json({"type": "sort_by_priority"})
    notice = until_type(ws, "notice")
    return notice, ready(ws)


def test_sp02_a_facilitator_sorts_the_rooms_tickets_in_jira(jclient, japp, atlassian):
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        assert ready(ws)["ticket"]["key"] == "SHOP-134"
        notice, snap = sort(ws)

    assert board_keys(atlassian) == SORTED
    assert atlassian.rank_calls and all(len(c["issues"]) <= 50 for c in atlassian.rank_calls)
    assert notice["message"] == "Sorted by priority in Jira: 9 tickets moved."
    # The room reloaded in the new order: the first unestimated High ticket comes first.
    assert snap["ticket"]["key"] == "SHOP-142"
    assert [t["key"] for t in snap["up_next"]][:2] == ["SHOP-134", "SHOP-138"]

    # Sorting again moves nothing and sends nothing.
    atlassian.rank_calls.clear()
    with facilitator(jclient) as ws:
        ready(ws)
        notice, _ = sort(ws)
    assert atlassian.rank_calls == []
    assert notice["message"] == "Already sorted by priority: nothing moved in Jira."


def test_sp02_other_issues_and_sub_tasks_keep_their_places(jclient, japp, atlassian):
    issues = atlassian.boards[1]["issues"]
    # An epic, a ticket in progress (the filter leaves it out) and a sub-task.
    issues.insert(1, _issue({"key": "SHOP-200", "type": "Epic", "priority": "Low"}, 90))
    issues.insert(3, _issue({"key": "SHOP-201", "status": "In Progress", "priority": "Low"}, 91))
    issues.insert(5, _issue({"key": "SHOP-202", "type": "Sub-task", "priority": "High"}, 92))
    japp.state.store.update("team-a", queue_filter=QueueFilter(subtasks=True))
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        ready(ws)
        sort(ws)

    keys = board_keys(atlassian)
    assert (keys[1], keys[3], keys[5]) == ("SHOP-200", "SHOP-201", "SHOP-202")
    assert [k for k in keys if k not in ("SHOP-200", "SHOP-201", "SHOP-202")] == SORTED


def test_sp02_jql_narrows_what_moves(jclient, japp, atlassian):
    japp.state.store.update("team-a", queue_filter=QueueFilter(jql="labels = catalog"))
    connect(japp, atlassian)
    before = board_keys(atlassian)
    catalog = [
        i["key"] for i in atlassian.boards[1]["issues"] if "catalog" in i["fields"]["labels"]
    ]

    with facilitator(jclient) as ws:
        ready(ws)
        sort(ws)

    after = board_keys(atlassian)
    others = [k for k in before if k not in catalog]
    assert [k for k in after if k not in catalog] == others
    assert [after.index(k) for k in others] == [before.index(k) for k in others]


def test_sp03_sorting_is_refused_once_someone_has_voted(jclient, japp, atlassian):
    connect(japp, atlassian)
    before = board_keys(atlassian)

    with facilitator(jclient) as ws:
        ready(ws)
        ws.send_json({"type": "vote", "card": "5"})
        state(ws, lambda s: any(p["voted"] for p in s["players"]))
        ws.send_json({"type": "sort_by_priority"})
        error = until_type(ws, "error")

    assert error["code"] == "round_in_progress"
    assert board_keys(atlassian) == before and atlassian.rank_calls == []


def test_sp03_players_cannot_sort(jclient, japp, atlassian):
    connect(japp, atlassian)
    before = board_keys(atlassian)

    with open_ws(jclient, ROOM, None, ("p-ana", "Ana")) as ws:
        ready(ws)
        ws.send_json({"type": "sort_by_priority"})
        assert until_type(ws, "error")["code"] == "forbidden"

    assert board_keys(atlassian) == before


def test_sp04_a_connection_without_the_priority_permission_says_to_reconnect(
    jclient, japp, atlassian
):
    atlassian.priority_permission = False
    connect(japp, atlassian)
    before = board_keys(atlassian)

    with facilitator(jclient) as ws:
        ready(ws)
        ws.send_json({"type": "sort_by_priority"})
        error = until_type(ws, "error")

    assert error["code"] == "jira_priority_permission"
    assert "connect Jira again" in error["message"]
    assert board_keys(atlassian) == before


def test_sp04_jira_refusing_part_way_shows_its_message_and_the_room_reloads(
    jclient, japp, atlassian
):
    atlassian.fail_rank_after = 1  # the first call goes through, the next is refused
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        ready(ws)
        ws.send_json({"type": "sort_by_priority"})
        error = until_type(ws, "error")
        snap = ready(ws)

    assert error["code"] == "jira_rejected"
    assert "Rank refused by the fake Jira" in error["message"]
    assert len(atlassian.rank_calls) == 1
    # The room shows Jira's order as it now is.
    queue_keys = [snap["ticket"]["key"]] + [t["key"] for t in snap["up_next"]]
    board = [k for k in board_keys(atlassian) if k in queue_keys]
    assert queue_keys == board[: len(queue_keys)]
