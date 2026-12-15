"""Setting up a demo room: cases DR-18 to DR-20 and DR-22 (design.md, "Demo rooms").

DR-19 and DR-22 at Unit level, the others at Integration level.
"""

import pytest

from app.demo.backlog import DemoBacklog
from app.room.ports import BacklogError
from app.room.queue_filter import QueueFilter
from tests.test_demo_rooms import demo, demo_app, new_demo, state, until, visit  # noqa: F401

DEFAULT_QUEUE = 8  # the unestimated tickets of the 12 the default filter takes


def settings_of(client, slug):
    return client.get(f"/api/rooms/{slug}").json()["settings"]


def save(client, slug, body, **kw):
    return client.patch(f"/api/demo/{slug}/settings", json=body, **kw)


def test_dr18_anyone_sets_up_a_demo_room(demo):  # noqa: F811
    slug = new_demo(demo)
    shown = settings_of(demo, slug)
    assert shown["jira"]["connected"] is True
    assert shown["jira"]["site"]["name"] == "Demo Co"
    assert shown["jira"]["board"]["name"] == "SHOP board"
    assert shown["delegates"] == [
        {"provider": "google", "identifier": "dana@example.com", "role": "facilitator"}
    ]
    assert shown["scale"]["kind"] == "fibonacci"

    ws, join = visit(demo, slug)
    with ws:
        ws.send_json(join)
        until(ws, state(lambda s: s["you"]["seated"]))
        body = {
            "scale": {"kind": "tshirt", "mapping": {"S": 2, "M": 3, "L": 5}},
            "timer_seconds": 45,
            "sound": False,
            "auto_reveal": True,
            "queue_filter": {"in_progress": True},
        }
        response = save(demo, slug, body)  # no sign-in
        assert response.status_code == 200, response.text
        assert response.json()["settings"]["queue_filter"]["in_progress"] is True

        snap = until(ws, state(lambda s: s["auto_reveal"] and not s["sound"]))
        assert snap["backlog"]["filter_changed"] is True  # applies at Reload backlog
    after = settings_of(demo, slug)
    assert after["timer_seconds"] == 45 and after["scale"]["kind"] == "tshirt"

    for refused in ({"slug": "mine"}, {"delegates": []}, {"timer_seconds": 0}):
        assert save(demo, slug, refused).status_code == 422
    assert save(demo, "demo-nothere", {"sound": True}).status_code == 404
    foreign = save(demo, slug, {"sound": True}, headers={"origin": "https://evil.example.org"})
    assert foreign.status_code == 403
    assert settings_of(demo, slug)["sound"] is False


# DR-19: the demo backlog follows the queue filter.


def load(chosen: QueueFilter | None = None):
    """What the demo room loads with this filter (load_backlog's sync core, so no event loop
    is needed after the browser tests have run)."""
    return DemoBacklog(lambda: chosen or QueueFilter()).backlog(chosen or QueueFilter())


def keys(tickets):
    return {t["key"] for t in tickets}


def test_dr19_the_default_queue_and_counters_are_as_before():
    tickets = load()
    assert len(tickets) == 12
    assert sum(t["story_points"] is None for t in tickets) == DEFAULT_QUEUE
    assert {"SHOP-151", "SHOP-152", "SHOP-153", "SHOP-154"}.isdisjoint(keys(tickets))


@pytest.mark.parametrize(
    ("toggle", "key"),
    [("subtasks", "SHOP-152"), ("in_progress", "SHOP-153"), ("resolved", "SHOP-154")],
)
def test_dr19_each_choice_adds_its_tickets(toggle, key):
    tickets = load(QueueFilter(**{toggle: True}))
    assert key in keys(tickets) and len(tickets) == 13
    assert "SHOP-151" not in keys(tickets)  # the epic never enters


def test_dr19_simple_jql_narrows_and_other_jql_is_refused():
    assert keys(load(QueueFilter(jql="labels = payments"))) == {"SHOP-142", "SHOP-143", "SHOP-145"}
    assert keys(load(QueueFilter(jql="type in (Bug) AND priority = High"))) == {
        "SHOP-136",
        "SHOP-140",
    }
    assert keys(load(QueueFilter(jql="labels in(payments)"))) == {
        "SHOP-142",
        "SHOP-143",
        "SHOP-145",
    }
    assert keys(load(QueueFilter(jql="  PRIORITY=High   and  type = Bug "))) == {
        "SHOP-136",
        "SHOP-140",
    }
    with pytest.raises(BacklogError) as refused:
        load(QueueFilter(jql="sprint in openSprints()"))
    assert refused.value.code == "jira_bad_filter"
    assert "labels, type, priority, status and key" in str(refused.value)


def test_dr20_the_preview_follows_the_form_without_saving(demo):  # noqa: F811
    slug = new_demo(demo)
    preview = demo.post(
        f"/api/demo/{slug}/queue-preview", json={"queue_filter": {"in_progress": True}}
    )
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert data["count"] == DEFAULT_QUEUE + 1
    assert "SHOP-153" in {t["key"] for t in data["tickets"]}
    assert settings_of(demo, slug)["queue_filter"]["in_progress"] is False  # not saved

    bad = demo.post(f"/api/demo/{slug}/queue-preview", json={"queue_filter": {"jql": "x ~ y"}})
    assert bad.status_code == 422


def test_dr19_crafted_jql_is_read_at_once():
    import time

    for crafted in (
        "a=" + " " * 497 + "!",
        "a" + " " * 496 + "=a",
        " AND" * 125,
        "key=" + "a " * 248,
    ):
        started = time.perf_counter()
        try:
            load(QueueFilter.from_dict({"jql": crafted}))
        except BacklogError:
            pass
        assert time.perf_counter() - started < 0.05, crafted[:20]


def test_dr22_sub_tasks_stand_in_their_parents_place():
    tickets = load(QueueFilter(subtasks=True))
    order = [t["key"] for t in tickets]

    assert "SHOP-136" not in order
    assert order[:5] == ["SHOP-131", "SHOP-134", "SHOP-152", "SHOP-155", "SHOP-138"]
    assert [t["rank"] for t in tickets] == list(range(1, len(tickets) + 1))
    for sub in tickets[2:4]:
        assert sub["parent"] == {
            "key": "SHOP-136",
            "summary": "Promo code field validation",
            "url": None,
        }
    assert tickets[0]["parent"] is None
    assert all(t.get("parent") is None for t in load())


# SP-06: a demo room sorts its own copy of the sample backlog.


def test_sp06_a_demo_room_sorts_its_sample_backlog_by_the_standard_priorities():
    backlog = DemoBacklog(QueueFilter)
    before = [t["key"] for t in backlog.tickets]

    count = backlog.sort(QueueFilter())  # sort_by_priority's sync core

    after = [t["key"] for t in backlog.tickets]
    order = {"Highest": 0, "High": 1, "Medium": 2, "Low": 3, "Lowest": 4}
    shown = backlog.backlog(QueueFilter())
    levels = [order[t["priority"]] for t in shown]
    assert levels == sorted(levels)
    assert count == sum(a != b for a, b in zip(before, after, strict=True)) > 0
    # Tickets the filter leaves out (the epic, the sub-tasks, ...) keep their places.
    for key in ("SHOP-151", "SHOP-152", "SHOP-153", "SHOP-154", "SHOP-155"):
        assert after.index(key) == before.index(key)
    assert backlog.sort(QueueFilter()) == 0


def run(coroutine):
    """Run a coroutine that never waits, without an event loop (see load above)."""
    try:
        coroutine.send(None)
    except StopIteration as done:
        return done.value
    raise AssertionError("the coroutine waited")


def test_te09_a_demo_room_edits_its_own_copy_of_a_ticket():
    backlog = DemoBacklog(QueueFilter)
    before = {t["key"]: t for t in backlog.backlog(QueueFilter())}["SHOP-134"]
    assert before["markdown"] and before["lost"] == []
    levels = run(backlog.priorities("demo"))
    assert [p["name"] for p in levels] == ["Highest", "High", "Medium", "Low", "Lowest"]

    run(
        backlog.edit_ticket(
            "demo", "SHOP-134", description="New *text*", priority_id="1", comment="Noted"
        )
    )

    after = {t["key"]: t for t in backlog.backlog(QueueFilter())}["SHOP-134"]
    assert after["markdown"] == "New *text*"
    assert "<em>text</em>" in after["description"]
    assert after["priority"] == "Highest" and after["priority_id"] == "1"
    assert backlog.comments == [("SHOP-134", "Noted")]
    # Another demo room starts from the untouched sample.
    fresh = {t["key"]: t for t in DemoBacklog(QueueFilter).backlog(QueueFilter())}["SHOP-134"]
    assert fresh["markdown"] == before["markdown"]
