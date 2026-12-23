"""Tables of contents: USLM's four shapes read into one list of entries, and the entries nested.

    entries(toc)   `tocItem` rows of a `layout`, `referenceItem`, `groupItem` and `header` as dictionaries
    nest(rows)     the depth of each entry, from the kinds of the entries before it
"""

from __future__ import annotations

import re

from lxml import etree

from .ids import BIG, SMALL, designator

LEVEL = {*BIG, "section", *SMALL, "rule"}
SKIP = {"footnote", "note", "page", "sidenote"}
WORD = {"sec": "section", "section": "section", "sections": "section", "chap": "chapter", "chapter": "chapter", "ch": "chapter",
        "part": "part", "subpart": "subpart", "subchapter": "subchapter", "title": "title", "subtitle": "subtitle",
        "article": "article", "art": "article", "division": "division", "subdivision": "subdivision", "rule": "rule"}
PATH = {"s": "section", "ch": "chapter", "sch": "subchapter", "pt": "part", "spt": "subpart", "st": "subtitle",
        "d": "division", "t": "title"}
OUTER = {"division": 0, "title": 1, "subtitle": 2}
LEAF = {"section", "article", "rule", *SMALL}


def name(el) -> str:
    return etree.QName(el).localname


def kids(el):
    return [c for c in el if isinstance(c.tag, str)]


def words(el) -> str:
    """Text without footnotes, marginal notes and page marks."""
    def raw(e) -> str:
        return (e.text or "") + "".join(
            ("" if not isinstance(c.tag, str) or name(c) in SKIP or "footnoteRef" in (c.get("class") or "") else raw(c)) +
            (c.tail or "") for c in e)
    return "" if el is None else re.sub(r"\s+", " ", raw(el)).strip()


def kind_of(text: str) -> str | None:
    m = re.match(r"[“\"]?\W*([A-Za-z]+)", text)
    return WORD.get(m[1].lower()) if m else None


def is_group(header) -> bool:
    """A `header` row that names a subchapter or part, and not the columns."""
    return re.fullmatch(r"toc\w+Header", header.get("role") or "") is not None and header.get("role") != "tocColumnHeader"


def entries(toc) -> list[dict]:
    """The entries in order, and among them the rows that head the columns, each `{"head": element}`."""
    out: list[dict] = []
    column: list = [None]

    def add(el, kind, d, label, target, depth, group=False, link=None, stated=False, num=None, title=None) -> None:
        out.append({"el": el, "kind": kind, "num": designator(words(d)) if num is None else num,
                    "title": words(label) if title is None else title, "target": " ".join(map(words, target)) if isinstance(target, list) else words(target), "cells": (d, label, *target) if isinstance(target, list) else (d, label, target),
                    "depth": depth, "group": group, "link": link, "stated": stated})

    def visit(el, depth: int) -> None:
        for c in kids(el):
            n = name(c)
            if n == "header" and is_group(c):
                t = words(c)
                m = re.match(r"((?:sub)?(?:chapter|part|title|division)\s+\S+?)\s*[—-]\s*(.*)", t, re.I)
                add(c, kind_of(t), None, next(iter(kids(c)), c), None, depth, group=True, stated=True,
                    num=designator(m[1]) if m else "", title=m[2] if m else t)
            elif n == "headingItem" and (d := next(iter(kids(c)), None)) is not None and kind_of(words(d)) and len(words(d).split()) > 1:
                # `Part VII. | Base Erosion and Anti-abuse Tax`: an entry, tagged as a heading.
                add(c, kind_of(words(d)), d, next(iter(kids(c)[1:]), None), None, depth, group=True, stated=True)
            elif n in ("headingItem", "header"):
                column[0] = kind_of(words(c)) or column[0]
                out.append({"head": c})
            elif n in ("referenceItem", "tocItem"):
                cells = {name(x): x for x in reversed(kids(c)) if name(x) in ("designator", "label")}
                cols = [x for x in kids(c) if name(x) == "column"]
                if cols:
                    cells = dict(zip(("designator", "label"), cols))
                    cells["target"] = cols[2:] or None
                else:
                    # A list of plans prints four columns: number, agency, date, page.
                    cells["target"] = [x for x in kids(c) if name(x) == "target" or name(x) == "label" and x is not
                                       next(y for y in kids(c) if name(y) == "label")] or None
                d = words(cells.get("designator"))
                link = next((r.get("href") for r in c.iter("{*}ref") if r.get("href")), None)
                step = re.match(r"([a-z]+)(?=[0-9A-Z])", (link or "").rsplit("/", 1)[-1])
                kind = c.get("role") or (None if re.match(r"[“\"]?\d", d) else kind_of(d))
                kind = kind if kind in LEVEL else "subsection" if d.startswith("(") else None
                add(c, kind or (PATH.get(step[1]) if step else None) or column[0], cells.get("designator"), cells.get("label"),
                    cells.get("target"), depth, link=link, stated=kind is not None)
                visit(c, depth + 1)  # 1 U.S.C. ch. 3 lists the subsections of its sections
            elif n == "groupItem":
                cells = {name(x): x for x in kids(c) if name(x) in ("designator", "label")}
                add(c, c.get("role") if c.get("role") in LEVEL else kind_of(words(cells.get("designator"))),
                    cells.get("designator"), cells.get("label"), None, depth, group=True, stated=True)
                visit(c, depth + 1)
            elif n in ("layout", "row", "toc", "index"):
                visit(c, depth)
    visit(toc, 0)
    return out


def nest(rows: list[dict]) -> list[int]:
    """How deep each entry of a table stands.

    USLM's groups give the depth where the file has them. A flat list gives it by the kinds: an entry goes back to
    the depth of the last open entry of its kind, and an entry of a kind that is not open goes under the last entry
    that can hold others.
    """
    out: list[int] = []
    open_: list = []  # open_: (kind, group depth) of the entries that can hold the next one
    for r in rows:
        if "head" in r:
            out.append(-1)
            continue
        k = r["kind"]
        while open_ and open_[-1][1] > r["depth"]:
            open_.pop()
        while open_ and open_[-1][0] in LEAF and open_[-1][1] >= r["depth"]:
            open_.pop()
        if k in OUTER:
            while open_ and (open_[-1][0] not in OUTER or OUTER[open_[-1][0]] >= OUTER[k]):
                open_.pop()
        elif k not in LEAF and any(o[0] == k for o in open_):
            while open_[-1][0] != k:
                open_.pop()
            open_.pop()
        out.append(len(open_))
        open_.append((k, r["depth"]))
    return out
