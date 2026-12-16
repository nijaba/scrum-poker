"""Editing a ticket from the room in a real browser: cases TE-08, TE-13 and TE-14."""

import json

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import BACKLOG, Table, serve, sign_in


def allow_edits(table: Table, on: bool = True) -> None:
    """The owner turns Edit tickets in Jira on, as Room settings does (TE-13 uses the page)."""
    url = f"{table.base}/api/rooms/{table.slug}"
    response = table.owner.request.patch(url, data={"ticket_edits": on})
    assert response.status == 200, response.text()


def test_te08_a_facilitator_edits_the_ticket_and_everyone_sees_it(table):
    allow_edits(table)
    fay = table.join("Fay", facilitator=True)
    ana = table.join("Ana")
    page = fay.page
    expect(page.get_by_role("heading", name="Order confirmation page redesign")).to_be_visible()
    expect(ana.page.get_by_role("button", name="Edit in Jira")).to_have_count(0)

    page.get_by_role("button", name="Edit in Jira").click()
    dialog = page.get_by_role("dialog", name="Edit SHOP-134 in Jira")
    expect(dialog).to_be_visible()
    priority = dialog.get_by_label("Priority")
    expect(priority.locator("option")).to_have_text(["Highest", "High", "Medium", "Low", "Lowest"])
    expect(priority).to_have_value("3")  # Medium
    description = dialog.get_by_label("Description")
    expect(description).not_to_have_value("")

    expect(dialog.get_by_label("Add a comment")).to_have_count(0)  # TE-14: its own button

    priority.select_option(label="Highest")
    description.fill("Show the **order number** first.\n- items\n- delivery window")
    dialog.get_by_role("button", name="Save in Jira").click()

    expect(dialog).to_be_hidden()
    expect(page.get_by_role("status").filter(has_text="Saved in Jira.")).to_be_visible()
    for seat in (fay, ana):
        card = seat.page.locator("strong", has_text="order number")
        expect(card.first).to_be_visible()
        expect(seat.page.get_by_text("Highest").first).to_be_visible()


def test_te14_a_facilitator_comments_without_touching_the_ticket(tabled):
    allow_edits(tabled)
    fay = tabled.join("Fay", facilitator=True)
    ana = tabled.join("Ana")
    page = fay.page
    expect(ana.page.get_by_role("button", name="Comment in Jira")).to_have_count(0)

    page.get_by_role("button", name="Comment in Jira").click()
    dialog = page.get_by_role("dialog", name="Comment on SHOP-134 in Jira")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_label("Description")).to_have_count(0)
    expect(dialog.get_by_label("Priority")).to_have_count(0)

    dialog.get_by_role("button", name="Add comment").click()
    expect(dialog.get_by_role("alert")).to_have_text("Write a comment first.")

    dialog.get_by_label("Comment").fill("Agreed in refinement")
    dialog.get_by_role("button", name="Add comment").click()
    # The description keeps the table Markdown cannot hold: no question about losing it.
    expect(dialog).to_be_hidden()
    expect(page.get_by_role("status").filter(has_text="Saved in Jira.")).to_be_visible()
    expect(page.locator("table")).to_be_visible()
    expect(page.get_by_text("Medium").first).to_be_visible()


def with_a_table() -> list[dict]:
    backlog = json.loads(BACKLOG.read_text())
    first = next(t for t in backlog if t["key"] == "SHOP-134")
    first["rendered_description"] = (
        "<p>Sizes:</p><table><tr><th>Size</th><th>Px</th></tr><tr><td>S</td><td>320</td></tr>"
        '</table><p><font color="#de350b">Urgent</font></p>'
    )
    return backlog


@pytest.fixture
def tabled(browser, tmp_path):
    with serve(tmp_path, backlog=with_a_table()) as base:
        table = Table(browser, base)
        yield table
        table.close()


def test_te08_a_lossy_description_asks_before_saving(tabled):
    allow_edits(tabled)
    page = tabled.join("Fay", facilitator=True).page
    page.get_by_role("button", name="Edit in Jira").click()
    dialog = page.get_by_role("dialog", name="Edit SHOP-134 in Jira")
    expect(dialog).to_contain_text("formatting Markdown cannot hold: a table, text colour")

    dialog.get_by_label("Description").fill("Sizes: see Figma.")
    dialog.get_by_role("button", name="Save in Jira").click()
    expect(dialog.get_by_role("alert")).to_contain_text("Saving drops a table, text colour")
    dialog.get_by_role("button", name="Back").click()
    expect(dialog.get_by_label("Description")).to_have_value("Sizes: see Figma.")

    dialog.get_by_role("button", name="Save in Jira").click()
    dialog.get_by_role("button", name="Save and drop them").click()
    expect(dialog).to_be_hidden()
    expect(page.get_by_text("Sizes: see Figma.")).to_be_visible()


def test_te13_the_owner_turns_editing_on_in_room_settings(table):
    fay = table.join("Fay", facilitator=True)
    expect(fay.page.get_by_text("Facilitator controls")).to_be_visible()
    expect(fay.page.get_by_role("button", name="Edit in Jira")).to_have_count(0)
    expect(fay.page.get_by_role("button", name="Comment in Jira")).to_have_count(0)

    settings = table.owner.new_page()
    settings.goto(f"{table.url}/settings")
    switch = settings.get_by_role("checkbox", name="Edit tickets in Jira")
    expect(switch).not_to_be_checked()
    expect(switch).to_be_enabled()
    switch.check()
    settings.get_by_role("button", name="Save changes").click()
    expect(settings.get_by_text("Saved.")).to_be_visible()

    # The live room shows it at once, without a reload.
    expect(fay.page.get_by_role("button", name="Edit in Jira")).to_be_visible()
    expect(fay.page.get_by_role("button", name="Comment in Jira")).to_be_visible()


def test_te13_a_co_owner_sees_the_switch_but_cannot_change_it(table):
    url = f"{table.base}/api/rooms/{table.slug}"
    co_owner = {"provider": "google", "identifier": "delegate@example.com", "role": "co_owner"}
    response = table.owner.request.patch(url, data={"delegates": [co_owner]})
    assert response.status == 200, response.text()

    page = table.new_context().new_page()
    sign_in(page, table.base, "Dee Delegate")
    page.goto(f"{table.url}/settings")
    expect(page.get_by_role("checkbox", name="Edit tickets in Jira")).to_be_disabled()
    expect(
        page.get_by_text("Only the room's owner, owner@example.com, can turn this")
    ).to_be_visible()
    page.get_by_role("button", name="Save changes").click()
    expect(page.get_by_text("Saved.")).to_be_visible()  # the rest of the page still saves
