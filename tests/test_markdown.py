"""Descriptions as Markdown: from Jira's rendered HTML, to ADF and to the room's HTML.

TE-01 to TE-03."""

from __future__ import annotations

import pytest

from app.jira.markdown import _md, from_html, to_adf, to_html


def md(rendered: str) -> str:
    return from_html(rendered)[0]


def lost(rendered: str) -> list[str]:
    return from_html(rendered)[1]


# TE-01: Jira's rendered HTML to Markdown


def test_te01_paragraphs_breaks_and_inline_marks():
    rendered = (
        "<p>First <b>bold</b> and <em>italic</em>, <del>gone</del> and <tt>code()</tt>.<br/>\n"
        "Next line.</p>\n<p>Second   paragraph\n with spaces.</p>"
    )
    assert md(rendered) == (
        "First **bold** and *italic*, ~~gone~~ and `code()`.\nNext line.\n\n"
        "Second paragraph with spaces."
    )
    assert lost(rendered) == []


def test_te01_headings_links_quotes_and_rules():
    rendered = (
        '<h2><a name="Goal"></a>Goal</h2>\n'
        '<p>See <a href="https://example.com/a(b)" class="external-link">the spec</a>'
        ' or <a href="mailto:team@example.com">mail us</a>.</p>\n'
        "<blockquote><p>Quoted <strong>text</strong></p></blockquote>\n<hr />\n<p>End</p>"
    )
    assert md(rendered) == (
        "## Goal\n\nSee [the spec](https://example.com/a%28b%29) or "
        "[mail us](mailto:team@example.com).\n\n"
        "> Quoted **text**\n\n---\n\nEnd"
    )


def test_te01_nested_lists():
    rendered = (
        '<ul class="alternate" type="square">\n<li>One</li>\n<li>Two\n<ol>\n<li>Two a</li>\n'
        "<li>Two b</li>\n</ol>\n</li>\n<li>Three</li>\n</ul>"
    )
    assert md(rendered) == "- One\n- Two\n  1. Two a\n  2. Two b\n- Three"


def test_te01_code_blocks_keep_language_and_text():
    rendered = (
        '<div class="code panel"><div class="codeContent panelContent">\n'
        '<pre class="code-python"><span class="code-keyword">def</span> f(a &lt; b):\n'
        "    <span>return</span> `x`\n</pre>\n</div></div>\n"
        '<div class="preformatted panel"><div class="preformattedContent panelContent">\n'
        "<pre>plain *text*</pre>\n</div></div>"
    )
    assert md(rendered) == (
        "```python\ndef f(a < b):\n    return `x`\n```\n\n```\nplain *text*\n```"
    )
    assert lost(rendered) == []


def test_te01_text_that_looks_like_markdown_is_escaped():
    rendered = "<p># not a heading, 2*3*4, [x] and snake_case_name</p><p>1. not a list</p>"
    assert md(rendered) == (
        "\\# not a heading, 2\\*3\\*4, \\[x\\] and snake_case_name\n\n1\\. not a list"
    )


@pytest.mark.parametrize(
    ("rendered", "what"),
    [
        ("<div class='table-wrap'><table class='confluenceTable'><tbody><tr><th>A</th><th>B</th>"
         "</tr><tr><td>1</td><td>2</td></tr></tbody></table></div>", "a table"),
        ('<p><span class="image-wrap"><img src="https://x/a.png" /></span></p>', "an image"),
        ('<p><font color="#de350b">red</font></p>', "text colour"),
        ('<p><span style="color: rgb(255, 0, 0);">red</span></p>', "text colour"),
        ("<p><ins>under</ins></p>", "underline"),
        ("<p>x<sup>2</sup></p>", "superscript"),
        ("<p>H<sub>2</sub>O</p>", "subscript"),
        ('<div class="panel" style="border-width: 1px;"><div class="panelContent"><p>note</p>'
         "</div></div>", "a panel"),
        ('<p><a href="https://s.atlassian.net/secure/ViewProfile.jspa?accountId=1" '
         'class="user-hover" data-account-id="1">Sam Lee</a></p>', "a mention"),
    ],
)  # fmt: skip
def test_te01_what_markdown_cannot_hold_is_named(rendered, what):
    assert lost(rendered) == [what]


def test_te01_table_text_stays_editable():
    rendered = (
        "<table><tbody><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></tbody></table>"
    )
    assert md(rendered) == "A | B\n\n1 | 2"


def test_te01_scripts_and_unknown_tags_leave_no_markup():
    rendered = "<p>a<script>alert(1)</script><blink>b</blink><style>p{}</style></p><foo>c</foo>"
    assert md(rendered) == "ab\n\nc"
    assert lost(rendered) == []


def test_te01_each_loss_named_once_in_order():
    rendered = "<p><ins>a</ins><img src='x'><ins>b</ins><sup>c</sup></p>"
    assert lost(rendered) == ["underline", "an image", "superscript"]


# TE-02: Markdown to ADF and to the room's HTML


def test_te02_inline_marks_and_breaks():
    doc = to_adf("a **b** *c* ~~d~~ `e` [f](https://x.example/)\nnext")
    assert doc == {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {"type": "text", "text": "a "},
                    {"type": "text", "text": "b", "marks": [{"type": "strong"}]},
                    {"type": "text", "text": " "},
                    {"type": "text", "text": "c", "marks": [{"type": "em"}]},
                    {"type": "text", "text": " "},
                    {"type": "text", "text": "d", "marks": [{"type": "strike"}]},
                    {"type": "text", "text": " "},
                    {"type": "text", "text": "e", "marks": [{"type": "code"}]},
                    {"type": "text", "text": " "},
                    {
                        "type": "text",
                        "text": "f",
                        "marks": [{"type": "link", "attrs": {"href": "https://x.example/"}}],
                    },
                    {"type": "hardBreak"},
                    {"type": "text", "text": "next"},
                ],
            }
        ],
    }


def test_te02_blocks():
    doc = to_adf("# Title\n\n- a\n  1. b\n\n> q\n\n```js\nx = 1\n```\n\n---")
    assert doc["content"] == [
        {"type": "heading", "attrs": {"level": 1}, "content": [{"type": "text", "text": "Title"}]},
        {
            "type": "bulletList",
            "content": [
                {
                    "type": "listItem",
                    "content": [
                        {"type": "paragraph", "content": [{"type": "text", "text": "a"}]},
                        {
                            "type": "orderedList",
                            "attrs": {"order": 1},
                            "content": [
                                {
                                    "type": "listItem",
                                    "content": [
                                        {
                                            "type": "paragraph",
                                            "content": [{"type": "text", "text": "b"}],
                                        }
                                    ],
                                }
                            ],
                        },
                    ],
                }
            ],
        },
        {
            "type": "blockquote",
            "content": [{"type": "paragraph", "content": [{"type": "text", "text": "q"}]}],
        },
        {
            "type": "codeBlock",
            "attrs": {"language": "js"},
            "content": [{"type": "text", "text": "x = 1"}],
        },
        {"type": "rule"},
    ]


def test_te02_code_mark_drops_other_marks_but_keeps_links():
    doc = to_adf("**`a`** [`b`](https://x.example/)")
    texts = doc["content"][0]["content"]
    assert texts[0] == {"type": "text", "text": "a", "marks": [{"type": "code"}]}
    assert texts[2]["marks"] == [
        {"type": "code"},
        {"type": "link", "attrs": {"href": "https://x.example/"}},
    ]


@pytest.mark.parametrize(
    "source",
    ["[x](javascript:alert(1))", "[x](data:text/html,hi)", "[x](ftp://h/f)", "[x](/relative)"],
)
def test_te02_unsafe_links_become_text(source):
    texts = to_adf(source)["content"][0]["content"]
    assert all("marks" not in t for t in texts)
    assert "href" not in to_html(source)


def test_te02_raw_html_stays_text():
    assert to_adf("<b>x</b>")["content"][0]["content"] == [{"type": "text", "text": "<b>x</b>"}]
    assert to_html("<script>alert(1)</script>") == "<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>"


def test_te02_empty_markdown_is_an_empty_description():
    assert to_adf("  \n") is None
    assert to_html("") == ""


def test_te02_room_html_is_sanitized_like_jiras():
    out = to_html("[a](https://x.example/) and ![img](https://x.example/p.png)")
    assert 'rel="noopener noreferrer nofollow"' in out
    assert "<img" not in out


# TE-03: Markdown out of a description and back


@pytest.mark.parametrize(
    "source",
    [
        "Plain text.",
        "First **bold** and *italic*, ~~gone~~ and `code()`.\nNext line.\n\nSecond.",
        "## Goal\n\nSee [the spec](https://example.com/spec) or [mail](mailto:a@example.com).",
        "- One\n- Two\n  1. Two a\n  2. Two b\n- Three",
        "> Quoted **text**\n\n---\n\nEnd",
        "```python\ndef f(a < b):\n    return `x`\n```",
        "\\# not a heading, 2\\*3\\*4, \\[x\\] and snake_case_name\n\n1\\. not a list",
    ],
)
def test_te03_markdown_comes_back_the_same(source):
    rendered = _md.render(source)  # as Jira would render it, before the room's sanitizer
    assert md(rendered) == source
    assert lost(rendered) == []
    assert md(to_html(source)) == source.replace("```python", "```")
