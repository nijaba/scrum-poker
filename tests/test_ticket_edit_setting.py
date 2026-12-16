"""Edit tickets in Jira, a room setting only the owner changes: cases TE-11 and TE-12
(Integration). The browser half, TE-13, is in tests/e2e/test_ticket_edit_e2e.py."""

import json
import sqlite3

from app.room.scales import fibonacci
from app.store.rooms import MIGRATIONS, SCHEMA, RoomStore
from tests.identities import DELEGATE, OWNER, headers, open_ws
from tests.test_demo_rooms import demo, demo_app, new_demo  # noqa: F401  (fixtures)

ROOM = "/ws/rooms/team-a"
DEE = {"provider": "google", "identifier": "delegate@example.com"}


def patch(client, body, identity=OWNER, path="/api/rooms/team-a"):
    return client.request("PATCH", path, headers=headers(client.app, identity), json=body)


def state(ws, predicate=lambda s: True):
    while True:
        msg = ws.receive_json()
        if msg["type"] == "state" and predicate(msg):
            return msg


def until_type(ws, kind):
    while True:
        msg = ws.receive_json()
        if msg["type"] == kind:
            return msg


def ready(ws):
    return state(ws, lambda s: s["backlog"]["state"] == "ready" and s.get("ticket"))


# TE-11: the setting


def test_te11_a_new_room_has_editing_off(client):
    body = client.get("/api/rooms/team-a", headers=headers(client.app, OWNER)).json()
    assert body["settings"]["ticket_edits"] is False
    assert client.app.state.store.get("team-a").ticket_edits is False


def test_te11_the_owner_turns_editing_on_and_off(client):
    response = patch(client, {"ticket_edits": True})
    assert response.status_code == 200, response.text
    assert response.json()["settings"]["ticket_edits"] is True
    assert client.app.state.store.get("team-a").ticket_edits is True

    assert patch(client, {"ticket_edits": False}).json()["settings"]["ticket_edits"] is False
    for bad in ("yes", 1, None):
        assert patch(client, {"ticket_edits": bad}).status_code == 422


def test_te11_a_co_owner_cannot_change_it(client):
    assert patch(client, {"delegates": [{**DEE, "role": "co_owner"}]}).status_code == 200

    refused = patch(client, {"ticket_edits": True, "timer_seconds": 45}, DELEGATE)
    assert refused.status_code == 403
    assert "owner" in refused.json()["detail"]
    record = client.app.state.store.get("team-a")
    assert record.ticket_edits is False and record.timer_seconds != 45  # nothing saved

    # The settings page sends every field: the same value goes through.
    same = patch(client, {"ticket_edits": False, "timer_seconds": 45}, DELEGATE)
    assert same.status_code == 200, same.text
    assert client.app.state.store.get("team-a").timer_seconds == 45


def test_te11_rooms_stored_before_the_setting_have_it_off(tmp_path):
    path = tmp_path / "rooms.sqlite3"
    db = sqlite3.connect(path)
    db.executescript(SCHEMA + "".join(MIGRATIONS[v] for v in (2, 3, 4, 5)))
    db.execute("PRAGMA user_version = 5")
    db.execute(
        "INSERT INTO rooms (slug, owner_provider, owner_subject, owner_label, scale,"
        " timer_seconds, sound, created_at) VALUES ('old', 'google', 'g', 'o@x.com', ?, 30, 0,"
        " '2026-01-01')",
        (json.dumps(fibonacci().to_dict()),),
    )
    db.commit()
    db.close()

    store = RoomStore(path)
    assert store.get("old").ticket_edits is False
    assert store.update("old", ticket_edits=True).ticket_edits is True
    store.close()


def test_te11_a_demo_room_starts_with_editing_on_and_can_turn_it_off(demo):  # noqa: F811
    slug = new_demo(demo)
    assert demo.get(f"/api/rooms/{slug}").json()["settings"]["ticket_edits"] is True

    saved = demo.patch(f"/api/demo/{slug}/settings", json={"ticket_edits": False})
    assert saved.status_code == 200, saved.text
    assert saved.json()["settings"]["ticket_edits"] is False


# TE-12: the live room


def test_te12_with_editing_off_the_room_refuses_edits(client, jira):
    with open_ws(client, ROOM, OWNER, ("p-own", "Olive")) as ws:
        snap = ready(ws)
        assert "edit" not in snap

        ws.send_json({"type": "edit_options"})
        assert until_type(ws, "error")["code"] == "edits_off"
        ws.send_json({"type": "edit_ticket", "key": snap["ticket"]["key"], "comment": "Hi"})
        error = until_type(ws, "error")
        assert error["code"] == "edits_off"
        assert "owner" in error["message"]
    assert jira.edits == []


def test_te12_turning_editing_on_and_off_reaches_the_live_room(client, jira):
    with open_ws(client, ROOM, OWNER, ("p-own", "Olive")) as ws:
        key = ready(ws)["ticket"]["key"]

        assert patch(client, {"ticket_edits": True}).status_code == 200
        state(ws, lambda s: "edit" in s)
        ws.send_json({"type": "edit_ticket", "key": key, "comment": "Agreed"})
        assert until_type(ws, "notice")["message"] == "Saved in Jira."

        assert patch(client, {"ticket_edits": False}).status_code == 200
        state(ws, lambda s: "edit" not in s)
        ws.send_json({"type": "edit_ticket", "key": key, "comment": "Again"})
        assert until_type(ws, "error")["code"] == "edits_off"
    assert len(jira.edits) == 1
