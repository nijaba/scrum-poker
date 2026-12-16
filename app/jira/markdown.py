"""Ticket descriptions edited as Markdown (design.md, "Editing a ticket from the room").

Jira's rendered description becomes Markdown, with a list of what Markdown cannot hold;
Markdown becomes Atlassian Document Format for Jira, and HTML for the room. A new line
is a line break, as on GitHub. Links only to http, https and mailto addresses.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote

from markdown_it import MarkdownIt

from app.jira.html import clean

SCHEMES = ("http:", "https:", "mailto:")
LIMIT = 32_000  # characters in a description or comment

_md = MarkdownIt("commonmark", {"html": False, "breaks": True}).enable("strikethrough")
_md.disable("image")  # "![a](b)" stays a "!" and a link
_md.validateLink = lambda url: url.strip().lower().startswith(SCHEMES)

# ---------------------------------------------------------------------------
# Jira's rendered HTML to Markdown

_VOID = {"br", "hr", "img", "input", "meta", "link", "col", "area", "wbr", "source"}
_DROP = {"script", "style", "template", "head", "title", "iframe", "object", "noscript"}
_BLOCK = {
    "p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "pre", "blockquote",
    "hr", "table", "thead", "tbody", "tfoot", "tr", "th", "td", "section", "article",
    "dl", "dt", "dd", "figure", "body", "html",
}  # fmt: skip


class _Node:
    def __init__(self, tag: str, attrs: dict[str, str]) -> None:
        self.tag = tag
        self.attrs = attrs
        self.children: list[_Node | str] = []

    def cls(self) -> list[str]:
        return self.attrs.get("class", "").split()


class _Tree(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("body", {})
        self.stack = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = _Node(tag, {k: v or "" for k, v in attrs})
        self.stack[-1].children.append(node)
        if tag not in _VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.stack[-1].children.append(_Node(tag, {k: v or "" for k, v in attrs}))

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data: str) -> None:
        self.stack[-1].children.append(data)


class _Writer:
    def __init__(self) -> None:
        self.lost: list[str] = []

    def lose(self, what: str) -> None:
        if what not in self.lost:
            self.lost.append(what)

    # Blocks -----------------------------------------------------------------

    def blocks(self, nodes: list[_Node | str]) -> list[str]:
        out: list[str] = []
        run: list[_Node | str] = []

        def flush() -> None:
            text = _paragraph(self.inline(run))
            if text:
                out.append(text)
            run.clear()

        for node in nodes:
            if isinstance(node, _Node) and node.tag in _DROP:
                continue
            if isinstance(node, _Node) and node.tag in _BLOCK:
                flush()
                out.extend(self.block(node))
            else:
                run.append(node)
        flush()
        return out

    def block(self, node: _Node) -> list[str]:
        tag = node.tag
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            text = _paragraph(self.inline(node.children)).replace("\n", " ")
            return [f"{'#' * int(tag[1])} {text}"] if text else []
        if tag == "hr":
            return ["---"]
        if tag == "pre":
            return [self.code(node)]
        if tag in ("ul", "ol"):
            return [self.listing(node)] if node.children else []
        if tag == "blockquote":
            inner = "\n\n".join(self.blocks(node.children))
            return ["\n".join(f"> {line}".rstrip() for line in inner.split("\n"))] if inner else []
        if tag == "table":
            self.lose("a table")
            return self.table(node)
        if tag == "div":
            classes = node.cls()
            if "code" in classes or "preformatted" in classes:
                pass  # a code panel: its <pre> carries the code
            elif "panel" in classes:
                self.lose("a panel")
            self.styled(node)
        return self.blocks(node.children)

    def code(self, node: _Node) -> str:
        text = _text(node).strip("\n")
        inner = [c for c in node.children if isinstance(c, _Node) and c.tag == "code"]
        classes = node.cls() + (inner[0].cls() if inner else [])
        language = next(
            (c.split("-", 1)[1] for c in classes if c.startswith(("code-", "language-"))), ""
        )
        longest = max((len(m) for m in re.findall(r"`{3,}", text)), default=2)
        fence = "`" * (longest + 1)
        return f"{fence}{language}\n{text}\n{fence}"

    def listing(self, node: _Node) -> str:
        ordered = node.tag == "ol"
        try:
            number = int(node.attrs.get("start") or 1)
        except ValueError:
            number = 1
        lines: list[str] = []
        for item in node.children:
            if not isinstance(item, _Node):
                continue  # whitespace between items
            if item.tag != "li":
                if item.tag in ("ul", "ol"):  # a list straight inside a list
                    lines.extend("  " + line for line in self.listing(item).split("\n"))
                continue
            marker = f"{number}. " if ordered else "- "
            number += 1
            parts = self.blocks(item.children)
            body = ""
            for part in parts:
                nested = part.startswith(("- ", "1. ")) or bool(re.match(r"\d+\. ", part))
                body += ("\n" if nested else "\n\n") + part if body else part
            pad = " " * len(marker)
            text = "\n".join(
                (pad + line if line and i else line) for i, line in enumerate(body.split("\n"))
            )
            lines.append(marker + text)
        return "\n".join(lines)

    def table(self, node: _Node) -> list[str]:
        rows: list[str] = []

        def walk(n: _Node) -> None:
            for child in n.children:
                if not isinstance(child, _Node):
                    continue
                if child.tag == "tr":
                    cells = [
                        _paragraph(self.inline(c.children)).replace("\n", " ")
                        for c in child.children
                        if isinstance(c, _Node) and c.tag in ("th", "td")
                    ]
                    if any(cells):
                        rows.append(" | ".join(cells))
                else:
                    walk(child)

        walk(node)
        return rows

    # Inline -----------------------------------------------------------------

    def styled(self, node: _Node) -> None:
        style = node.attrs.get("style", "").lower()
        coloured = re.search(r"(^|;)\s*(background-)?color\s*:", style)
        if coloured or (node.tag == "font" and node.attrs.get("color")):
            self.lose("text colour")

    def inline(self, nodes: list[_Node | str]) -> str:
        out = ""
        for node in nodes:
            if isinstance(node, str):
                out += _escape(re.sub(r"\s+", " ", node))
                continue
            tag = node.tag
            if tag in _DROP:
                continue
            if tag == "br":
                out += "\n"
                continue
            if tag == "img":
                self.lose("an image")
                continue
            if tag in _BLOCK:  # a block inside inline content: keep its text
                out += " " + self.inline(node.children) + " "
                continue
            self.styled(node)
            inner = self.inline(node.children)
            if tag in ("b", "strong"):
                out += _wrap(inner, "**")
            elif tag in ("i", "em", "cite", "var", "dfn"):
                out += _wrap(inner, "*")
            elif tag in ("del", "s", "strike"):
                out += _wrap(inner, "~~")
            elif tag in ("tt", "code", "kbd", "samp"):
                out += _code(_text(node))
            elif tag == "a":
                out += self.link(node, inner)
            elif tag in ("u", "ins"):
                self.lose("underline")
                out += inner
            elif tag == "sup":
                self.lose("superscript")
                out += inner
            elif tag == "sub":
                self.lose("subscript")
                out += inner
            else:
                out += inner
        return out

    def link(self, node: _Node, inner: str) -> str:
        href = node.attrs.get("href", "").strip()
        if "user-hover" in node.cls() or "data-account-id" in node.attrs:
            self.lose("a mention")
        if not href.lower().startswith(SCHEMES) or not inner.strip():
            return inner
        safe = quote(href, safe=":/?#@!$&'*+,;=%~-._")
        return f"[{inner}]({safe})"


def _text(node: _Node) -> str:
    return "".join(c if isinstance(c, str) else _text(c) for c in node.children)


def _wrap(inner: str, mark: str) -> str:
    stripped = inner.strip()
    if not stripped:
        return inner
    lead = inner[: len(inner) - len(inner.lstrip())]
    trail = inner[len(inner.rstrip()) :]
    return f"{lead}{mark}{stripped}{mark}{trail}"


def _code(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    if not text.strip():
        return text
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


_SPECIAL = re.compile(r"([\\`*\[\]<~])")
_UNDERSCORE = re.compile(r"(?<![0-9A-Za-z])_|_(?![0-9A-Za-z])")
_ENTITY = re.compile(r"&(?=#?\w+;)")


def _escape(text: str) -> str:
    text = _SPECIAL.sub(r"\\\1", text)
    text = _UNDERSCORE.sub(r"\\_", text)
    return _ENTITY.sub(r"\\&", text)


_LINE_START = re.compile(r"^(\s*)(#{1,6}(?=\s|$)|>|[-+](?=\s|$)|=+\s*$|(\d+)([.)])(?=\s|$))")


def _paragraph(text: str) -> str:
    lines = []
    for line in text.split("\n"):
        line = line.strip(" ")
        m = _LINE_START.match(line)
        if m:
            if m.group(3):
                at = m.start(4)
            else:
                at = m.start(2)
            line = line[:at] + "\\" + line[at:]
        lines.append(line)
    return "\n".join(lines).strip("\n")


def from_html(rendered: str) -> tuple[str, list[str]]:
    """Markdown for a rendered description, and what Markdown could not hold, in order."""
    tree = _Tree()
    tree.feed(rendered or "")
    tree.close()
    writer = _Writer()
    return "\n\n".join(writer.blocks(tree.root.children)), writer.lost


# ---------------------------------------------------------------------------
# Markdown to Atlassian Document Format, and to the room's HTML

_BLOCKS = {
    "paragraph_open": "paragraph",
    "heading_open": "heading",
    "bullet_list_open": "bulletList",
    "ordered_list_open": "orderedList",
    "list_item_open": "listItem",
    "blockquote_open": "blockquote",
}
_MARKS = {"strong_open": "strong", "em_open": "em", "s_open": "strike"}


def to_adf(markdown: str) -> dict[str, Any] | None:
    """The Markdown as an ADF document; None for an empty description."""
    if not markdown.strip():
        return None
    root: dict[str, Any] = {"type": "doc", "version": 1, "content": []}
    stack = [root]
    for token in _md.parse(markdown):
        if token.type in _BLOCKS:
            node: dict[str, Any] = {"type": _BLOCKS[token.type], "content": []}
            if token.type == "heading_open":
                node["attrs"] = {"level": int(token.tag[1])}
            elif token.type == "ordered_list_open":
                node["attrs"] = {"order": int(token.attrGet("start") or 1)}
            stack[-1]["content"].append(node)
            stack.append(node)
        elif token.type.endswith("_close") and token.nesting == -1:
            node = stack.pop()
            if not node["content"] and node["type"] == "paragraph":
                del node["content"]
        elif token.type == "inline":
            stack[-1]["content"].extend(_inline(token.children or []))
        elif token.type in ("fence", "code_block"):
            text = token.content.removesuffix("\n")
            block: dict[str, Any] = {"type": "codeBlock"}
            language = (token.info or "").split()[0] if token.info.strip() else ""
            if language:
                block["attrs"] = {"language": language}
            block["content"] = [{"type": "text", "text": text}] if text else []
            stack[-1]["content"].append(block)
        elif token.type == "hr":
            stack[-1]["content"].append({"type": "rule"})
    return root


def _inline(tokens: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    marks: list[dict[str, Any]] = []

    def text(value: str, extra: list[dict[str, Any]] | None = None) -> None:
        if not value:
            return
        node: dict[str, Any] = {"type": "text", "text": value}
        chosen = extra if extra is not None else list(marks)
        if chosen:
            node["marks"] = chosen
        prev = out[-1] if out else None
        if prev and prev["type"] == "text" and prev.get("marks") == node.get("marks"):
            prev["text"] += value
        else:
            out.append(node)

    for token in tokens:
        kind = token.type
        if kind == "text":
            text(token.content)
        elif kind in ("softbreak", "hardbreak"):
            out.append({"type": "hardBreak"})
        elif kind == "code_inline":
            links = [m for m in marks if m["type"] == "link"]
            text(token.content, [{"type": "code"}, *links])
        elif kind in _MARKS:
            marks.append({"type": _MARKS[kind]})
        elif kind == "link_open":
            marks.append({"type": "link", "attrs": {"href": token.attrGet("href")}})
        elif kind.endswith("_close"):
            if marks:
                marks.pop()
        elif kind == "html_inline":
            text(token.content)
    return out


def to_html(markdown: str) -> str:
    """The Markdown as the room shows it, sanitized like Jira's own rendering."""
    if not markdown.strip():
        return ""
    return clean(_md.render(markdown)).strip()
