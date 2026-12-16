# ruff: noqa: F811  (the Jira fixtures are imported from test_jira)
"""Editing a ticket from the room, through Jira: cases TE-04 to TE-07 (Integration)."""

from app.jira.markdown import LIMIT
from tests.identities import open_ws
from tests.test_jira import (  # noqa: F401  (fixtures)
    ROOM,
    atlassian,
    facilitator,
    japp,
    jclient,
    jira_settings,
    ready,
    state,
    until_type,
)
from tests.test_jira import connect as connect_jira

TABLE = "<p>Intro</p><table><tr><th>A</th></tr><tr><td>1</td></tr></table>"


def connect(app, atlassian):
    """Connect Jira, with the owner's Edit tickets in Jira on (TE-11 and TE-12 test it off)."""
    connect_jira(app, atlassian)
    app.state.store.update("team-a", ticket_edits=True)


def issue(atlassian, key):
    return next(i for i in atlassian.boards[1]["issues"] if i["key"] == key)


def save(ws, **fields):
    ws.send_json({"type": "edit_ticket", "key": "SHOP-134", **fields})


def nothing_sent(atlassian):
    return atlassian.edit_calls == [] and atlassian.comments == []


def test_te04_a_facilitator_saves_a_description_a_priority_and_a_comment(jclient, japp, atlassian):
    connect(japp, atlassian)

    with facilitator(jclient) as ws, open_ws(jclient, ROOM, None, ("p-ana", "Ana")) as pw:
        snap = ready(ws)
        assert snap["edit"]["key"] == "SHOP-134"
        assert snap["edit"]["lost"] == []
        markdown = snap["edit"]["markdown"]
        assert "edit" not in ready(pw)  # players never get the editing data

        ws.send_json({"type": "edit_options"})
        options = until_type(ws, "edit_options")
        assert [p["name"] for p in options["priorities"]] == [
            "Highest", "High", "Medium", "Low", "Lowest"
        ]  # fmt: skip
        assert options["error"] is None

        save(ws, description="Now **bold**\nand a new line", priority_id="1", comment="Agreed")
        assert until_type(ws, "notice")["message"] == "Saved in Jira."
        seen = state(pw, lambda s: s["ticket"]["priority"] == "Highest")
        snap = state(ws, lambda s: s["ticket"]["priority"] == "Highest")

    # One edit call with only what changed, then the comment.
    [(key, body)] = atlassian.edit_calls
    assert key == "SHOP-134"
    assert body["fields"]["priority"] == {"id": "1"}
    paragraph = body["fields"]["description"]["content"][0]["content"]
    assert paragraph[1] == {"type": "text", "text": "bold", "marks": [{"type": "strong"}]}
    assert {"type": "hardBreak"} in paragraph
    [(key, comment)] = atlassian.comments
    assert key == "SHOP-134" and comment["content"][0]["content"][0]["text"] == "Agreed"
    # Everyone sees the change at once; the queue did not move.
    for s in (seen, snap):
        assert s["ticket"]["key"] == "SHOP-134"
        assert "<strong>bold</strong><br>" in s["ticket"]["description"].replace("\n", "")
    assert snap["edit"]["markdown"] == "Now **bold**\nand a new line" != markdown
    assert snap["edit"]["priority_id"] == "1"


def test_te04_only_what_changed_is_sent(jclient, japp, atlassian):
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        snap = ready(ws)
        # The same description, a new priority: only the priority goes.
        save(ws, description=snap["edit"]["markdown"], priority_id="5")
        until_type(ws, "notice")
        # Only a comment: no edit call at all.
        save(ws, comment="Just a note")
        until_type(ws, "notice")

    assert [body for _, body in atlassian.edit_calls] == [{"fields": {"priority": {"id": "5"}}}]
    assert len(atlassian.comments) == 1


def test_te05_a_lossy_description_saves_only_once_the_loss_is_accepted(jclient, japp, atlassian):
    issue(atlassian, "SHOP-134")["renderedFields"]["description"] = TABLE
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        snap = ready(ws)
        assert snap["edit"]["lost"] == ["a table"]
        assert snap["edit"]["markdown"] == "Intro\n\nA\n\n1"

        save(ws, description="Intro only")
        error = until_type(ws, "error")
        assert error["code"] == "would_lose" and "a table" in error["message"]
        assert nothing_sent(atlassian)

        # A priority or a comment alone never touches the description: no question asked.
        save(ws, priority_id="2", comment="Fine")
        until_type(ws, "notice")
        assert [b["fields"] for _, b in atlassian.edit_calls] == [{"priority": {"id": "2"}}]

        save(ws, description="Intro only", accept_loss=True)
        until_type(ws, "notice")
        snap = state(ws, lambda s: s["edit"]["markdown"] == "Intro only")

    assert "description" in atlassian.edit_calls[-1][1]["fields"]
    assert snap["edit"]["lost"] == []


def test_te06_players_cannot_edit(jclient, japp, atlassian):
    connect(japp, atlassian)

    with open_ws(jclient, ROOM, None, ("p-ana", "Ana")) as ws:
        ready(ws)
        for command in ("edit_options", "edit_ticket"):
            ws.send_json({"type": command, "key": "SHOP-134", "comment": "Hi"})
            assert until_type(ws, "error")["code"] == "forbidden"

    assert nothing_sent(atlassian)


def test_te06_bad_edits_are_refused_and_nothing_reaches_jira(jclient, japp, atlassian):
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        ready(ws)
        refusals = [
            ({"key": "SHOP-138", "comment": "Hi"}, "ticket_moved"),
            ({"key": "SHOP-134", "comment": "x" * (LIMIT + 1)}, "too_long"),
            ({"key": "SHOP-134", "description": "x" * (LIMIT + 1)}, "too_long"),
            ({"key": "SHOP-134", "comment": "  \n "}, "empty_comment"),
            ({"key": "SHOP-134", "description": 5}, "bad_edit"),
            ({"key": "SHOP-134", "priority_id": "99"}, "unknown_priority"),
            ({"key": "SHOP-134"}, "nothing_to_save"),
        ]
        for fields, code in refusals:
            ws.send_json({"type": "edit_ticket", **fields})
            assert until_type(ws, "error")["code"] == code

    assert nothing_sent(atlassian)


def test_te07_a_connection_without_the_new_scopes_says_to_reconnect(jclient, japp, atlassian):
    atlassian.edit_permission = False
    atlassian.priority_permission = False
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        before = ready(ws)
        ws.send_json({"type": "edit_options"})
        options = until_type(ws, "edit_options")
        assert options["priorities"] == [] and "connect Jira again" in options["error"]

        save(ws, description="New text")
        error = until_type(ws, "error")
        with facilitator(jclient) as again:  # a fresh look at the room
            after = ready(again)

    assert error["code"] == "jira_edit_permission"
    assert "connect Jira again" in error["message"]
    assert after["ticket"]["description"] == before["ticket"]["description"]
    assert after["edit"]["markdown"] == before["edit"]["markdown"]


def test_te07_jira_refusing_an_edit_shows_its_message(jclient, japp, atlassian):
    atlassian.fail_edits = "Field 'description' cannot be set."
    connect(japp, atlassian)

    with facilitator(jclient) as ws:
        before = ready(ws)
        save(ws, description="New text")
        error = until_type(ws, "error")
        with facilitator(jclient) as again:  # a fresh look at the room
            after = ready(again)

    assert error["code"] == "jira_rejected"
    assert "cannot be set" in error["message"]
    assert after["edit"]["markdown"] == before["edit"]["markdown"]
