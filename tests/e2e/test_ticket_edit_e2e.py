"""Editing a ticket from the room in a real browser: case TE-08."""

import json

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import BACKLOG, Table, serve


def test_te08_a_facilitator_edits_the_ticket_and_everyone_sees_it(table):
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

    priority.select_option(label="Highest")
    description.fill("Show the **order number** first.\n- items\n- delivery window")
    dialog.get_by_label("Add a comment").fill("Agreed in refinement")
    dialog.get_by_role("button", name="Save in Jira").click()

    expect(dialog).to_be_hidden()
    expect(page.get_by_role("status").filter(has_text="Saved in Jira.")).to_be_visible()
    for seat in (fay, ana):
        card = seat.page.locator("strong", has_text="order number")
        expect(card.first).to_be_visible()
        expect(seat.page.get_by_text("Highest").first).to_be_visible()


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
