"""Sorting by priority in a real browser: case SP-05."""

from playwright.sync_api import expect


def test_sp05_the_facilitator_is_warned_then_sorts_in_jira(table):
    fay = table.join("Fay", facilitator=True)
    ana = table.join("Ana")
    page = fay.page
    first = "Order confirmation page redesign"
    expect(page.get_by_role("heading", name=first)).to_be_visible()

    page.get_by_role("button", name="Sort by priority").click()
    dialog = page.get_by_role("dialog", name="Sort by priority in Jira?")
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text("in Jira itself")
    expect(dialog).to_contain_text("There is no undo.")
    dialog.get_by_role("button", name="Cancel").click()
    expect(dialog).to_be_hidden()
    expect(page.get_by_role("heading", name=first)).to_be_visible()

    page.get_by_role("button", name="Sort by priority").click()
    dialog.get_by_role("button", name="Sort in Jira").click()
    expect(page.get_by_role("status").filter(has_text="Sorted by priority in Jira")).to_have_text(
        "Sorted by priority in Jira: 9 tickets moved."
    )
    # The first High ticket with no estimate now leads, for everyone.
    for seat in (fay, ana):
        expect(
            seat.page.get_by_role("heading", name="Save card details for faster checkout")
        ).to_be_visible()
    expect(ana.page.get_by_role("button", name="Sort by priority")).to_have_count(0)
