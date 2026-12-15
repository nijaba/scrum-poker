"""Sub-tasks in place of their parent (issue #64), in a real browser: case QF-16."""

import json

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import BACKLOG, Table, serve

PARENT = "Order confirmation page redesign"


def with_subtasks() -> list[dict]:
    backlog = json.loads(BACKLOG.read_text())
    parent = next(t for t in backlog if t["key"] == "SHOP-134")
    parent["subtasks"] = ["SHOP-301", "SHOP-300"]
    for key, summary in [("SHOP-300", "Write the copy"), ("SHOP-301", "Design the layout")]:
        backlog.append(
            {
                "key": key,
                "summary": summary,
                "type": "Sub-task",
                "parent": {"key": "SHOP-134", "summary": PARENT},
            }
        )
    return backlog


@pytest.fixture
def table(browser, tmp_path):
    with serve(tmp_path, backlog=with_subtasks()) as base:
        t = Table(browser, base)
        response = t.owner.request.patch(
            f"{base}/api/rooms/{t.slug}", data={"queue_filter": {"subtasks": True}}
        )
        assert response.ok, response.text()
        yield t
        t.close()


def test_qf16_a_sub_task_card_names_its_parent(table):
    fay = table.join("Fay", facilitator=True)
    card = fay.page.get_by_role("region", name="Current ticket")

    expect(card.get_by_role("heading", name="Design the layout")).to_be_visible()
    parent = card.get_by_role("link", name=f"Part of SHOP-134: {PARENT}")
    expect(parent).to_have_attribute("href", "https://shop.atlassian.net/browse/SHOP-134")
    expect(parent).to_have_attribute("target", "_blank")

    fay.press("Skip")
    expect(card.get_by_role("heading", name="Write the copy")).to_be_visible()
    fay.press("Skip")
    # The parent itself never comes up; the next ticket is an ordinary one.
    expect(card.get_by_role("heading", name="Address autocomplete at checkout")).to_be_visible()
    expect(card.get_by_text("Part of")).to_have_count(0)
