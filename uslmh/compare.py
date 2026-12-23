"""What a round trip has to keep: a comparable form of a USLM level.

One entry per level in document order: its kind, designator, heading, and text
blocks by name; then the references with their targets, the terms, provisos,
quotations, amending verbs, dates, footnotes, marginal notes, page markers, the
source credit, the notes, and the cells of its tables. Whitespace is dropped and dashes in
references are read as hyphens. Tables of contents are compared by the words of their entries.
"""

from __future__ import annotations

import re

from lxml import etree

from .from_uslm import KIND, NOTES, TEXT, holds_blocks, kids, name

APART = {"sidenote", "footnote", "endnote", "page", "toc", "table", "layout", "index"}

# A marginal note, footnote or page mark set inside a sentence is written after the
# block it interrupts, and its references go with it.
MOVED = {"sidenotes", "footnotes", "pages", "refs"}


def squash(s: str) -> str:
    return re.sub(r"[\s\u00ad\u200b]+", "", s)


def words(el, skip: set = frozenset()) -> str:
    out = [el.text or ""]
    for c in el:
        if isinstance(c.tag, str):
            n = name(c)
            is_note = n == "note" and c.get("type") == "footnote"
            if n not in skip and not is_note and n not in ("designator",):
                out.append(words(c, skip))
        out.append(c.tail or "")
    return "".join(out)


def all_words(el) -> str:
    """The words of a table of contents, without the notes and page marks set in it."""
    return (el.text or "") + "".join(
        ("" if not isinstance(c.tag, str) or name(c) in ("footnote", "note", "sidenote", "page") or
         "footnoteRef" in (c.get("class") or "") else all_words(c)) + (c.tail or "") for c in el)


def text(el) -> str:
    return squash(words(el, APART | set(KIND)))


def signature(el) -> dict:
    out: dict = {k: [] for k in ("levels", "refs", "terms", "provisos", "quotes", "verbs", "dates", "footnotes",
                                 "sidenotes", "pages", "credit", "notes", "cells", "contents")}
    for e in el.iter():
        if not isinstance(e.tag, str):
            continue
        n = name(e)
        if n in ("toc", "index"):
            out["contents"].append(squash(all_words(e)))
        in_toc = any(name(a) in ("toc", "index") for a in e.iterancestors())
        in_notes = any(name(a) in ("notes", *NOTES) for a in e.iterancestors())
        if n in KIND:
            row = [KIND[n]]
            blocks: list = []
            for c in kids(e):
                m = name(c)
                if m in ("num", "heading") and text(c):
                    row.append((m, text(c)))
                elif m in TEXT and text(c):
                    if blocks and blocks[-1][0] == m:
                        blocks[-1] = (m, blocks[-1][1] + text(c))
                    else:
                        blocks.append((m, text(c)))
            out["levels"].append((*row, *blocks))
        elif n in ("ref", "a") and e.get("href") and text(e) and not in_toc:
            out["refs"].append((text(e), re.sub(r"[\u2010-\u2015]", "-", e.get("href")).strip()))
        elif n == "term" and text(e):
            out["terms"].append(text(e))
        elif n == "proviso" and text(e):
            out["provisos"].append(text(e))
        elif (n == "quotedText" or n == "quotedContent" and not holds_blocks(e)) and text(e):
            out["quotes"].append(text(e))
        elif n == "amendingAction" and e.get("type") != "amend":
            out["verbs"].append(text(e))
        elif n in ("date", "approvedDate") and re.fullmatch(r"\d{4}-\d\d-\d\d", e.get("date") or ""):
            out["dates"].append((e.get("date"), text(e)))
        elif n in ("footnote", "endnote") or (n == "note" and e.get("type") == "footnote"):
            out["footnotes"].append(squash(words(e)))
        elif n == "sidenote":
            out["sidenotes"].append(squash(words(e)))
        elif n == "page":
            out["pages"].append(squash(words(e)))
        elif n == "sourceCredit":
            out["credit"].append(text(e))
        elif n == "note" and not in_notes or n == "note" and name(e.getparent()) == "notes":
            out["notes"].append(text(e))
        elif n in ("td", "th"):
            out["cells"].append(squash(words(e, {"footnote", "page"})))
    return out


def differences(a, b) -> list[str]:
    """The parts of the signature that differ."""
    x, y = signature(a), signature(b)
    return [k for k in x if (sorted(map(str, x[k])) if k in MOVED else x[k])
            != (sorted(map(str, y[k])) if k in MOVED else y[k])]
