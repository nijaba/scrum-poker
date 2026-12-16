"""Sorting by priority among the places the room's tickets hold: case SP-01 (Unit)."""

import random

from app.room.priority_sort import RANK_LIMIT, RankCall, apply, moved, rank_calls, sorted_order

LEVELS = {"A": 0, "B": 1, "C": 2}


def level_of(priorities):
    return lambda key: LEVELS.get(priorities.get(key), len(LEVELS))


def test_sp01_highest_first_equal_ones_keep_rank_and_others_stay_put():
    order = ["t1", "x", "t2", "t3", "e", "t4", "t5"]
    priorities = {"t1": "C", "t2": "A", "t3": None, "t4": "A", "t5": "weird"}
    chosen = {"t1", "t2", "t3", "t4", "t5"}

    new = sorted_order(order, chosen, level_of(priorities))

    # x and e (not the room's) keep their places; t2 and t4 (A) first, in rank order;
    # then t1 (C); no priority and an unknown one last, in rank order.
    assert new == ["t2", "x", "t4", "t1", "e", "t3", "t5"]
    assert moved(order, new) == 4
    calls = rank_calls(order, new, chosen)
    assert apply(order, calls) == new
    assert calls == [
        RankCall(("t2",), before="x"),
        RankCall(("t4", "t1"), after="x"),
        RankCall(("t3", "t5"), after="e"),
    ]


def test_sp01_runs_already_in_order_are_not_sent():
    order = ["t1", "x", "t2", "t3"]
    priorities = {"t1": "A", "t2": "C", "t3": "B"}
    new = sorted_order(order, {"t1", "t2", "t3"}, level_of(priorities))
    assert new == ["t1", "x", "t3", "t2"]
    assert rank_calls(order, new, {"t1", "t2", "t3"}) == [RankCall(("t3", "t2"), after="x")]


def test_sp01_a_sorted_backlog_sends_nothing():
    order = ["t1", "x", "t2"]
    new = sorted_order(order, {"t1", "t2"}, level_of({"t1": "A", "t2": "B"}))
    assert new == order and rank_calls(order, new, {"t1", "t2"}) == [] and moved(order, new) == 0


def test_sp01_long_runs_go_in_calls_of_at_most_fifty():
    order = [f"t{i}" for i in range(120)] + ["x"]
    chosen = set(order) - {"x"}
    priorities = {k: "A" if int(k[1:]) % 2 else "B" for k in chosen}
    new = sorted_order(order, chosen, level_of(priorities))
    calls = rank_calls(order, new, chosen)
    assert all(len(c.issues) <= RANK_LIMIT for c in calls)
    assert apply(order, calls) == new


def test_sp01_a_backlog_of_only_the_rooms_tickets():
    order = ["t1", "t2", "t3"]
    new = sorted_order(order, set(order), level_of({"t3": "A", "t2": "B", "t1": "C"}))
    assert new == ["t3", "t2", "t1"]
    assert apply(order, rank_calls(order, new, set(order))) == new


def test_sp01_any_backlog_ends_up_as_sorted():
    rng = random.Random(64)
    for _ in range(300):
        size = rng.randint(1, 140)
        order = [f"k{i}" for i in range(size)]
        chosen = {k for k in order if rng.random() < 0.7}
        priorities = {k: rng.choice(["A", "B", "C", None, "Z"]) for k in order}
        new = sorted_order(order, chosen, level_of(priorities))
        calls = rank_calls(order, new, chosen)
        assert apply(order, calls) == new
        assert all(len(c.issues) <= RANK_LIMIT for c in calls)
        assert all(set(c.issues) <= chosen for c in calls)
