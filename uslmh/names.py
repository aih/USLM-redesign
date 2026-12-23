"""Element names: HTML's own, and custom elements that begin `uslm-`."""

from __future__ import annotations

import re

from lxml import etree

XH = "http://www.w3.org/1999/xhtml"
H = f"{{{XH}}}"
U = H + "uslm-"


def html(tag: str, **attrs):
    """An element in the XHTML namespace. `data_through="…"` is written `data-through`."""
    el = etree.Element(H + tag, nsmap={None: XH})
    for k, v in attrs.items():
        if v is not None:
            el.set(k.replace("_", "-"), v)
    return el


def uslm(kind: str, **attrs):
    return html("uslm-" + kind, **attrs)


def law(el) -> str | None:
    """`chapter` for `<uslm-chapter>`, and None for an HTML element."""
    return el.tag[len(U):] if isinstance(el.tag, str) and el.tag.startswith(U) else None


def is_heading(el) -> bool:
    return isinstance(el.tag, str) and re.fullmatch(r"h[1-6]", el.tag[len(H):]) is not None


def is_note_mark(el) -> bool:
    return el.tag == H + "a" and el.get("role") == "doc-noteref"
