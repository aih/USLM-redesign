"""The rules the RELAX NG schema cannot state.

    python -m uslmh check FILE…

1. An `id` occurs once.
2. The `id` of a level below a section is its parent's `id`, a slash, and the
   designator its number prints. Text set in notes and quotations has no path.
3. A link inside the document reaches an `id`, or a part named by a path (`:lead`).
4. An operation holds what its `data-op` calls for.
5. `data-cont` follows a block.
"""

from __future__ import annotations

import re

from .ids import SMALL, clean, designator

H = "{http://www.w3.org/1999/xhtml}"
HEADINGS = {H + f"h{i}" for i in range(1, 7)}
NEEDS = {"strike": ("old",), "replace": ("old", "new"), "insert": ("new",), "redesignate": ("old", "new"),
         "restate": ("new",), "repeal": ()}


def number(sec):
    for c in sec[:2]:
        if c.get("data-law") == "num":
            return c
        if c.tag in HEADINGS and len(c) and c[0].get("data-law") == "num":
            return c[0]
    return None


def check(root, links: bool = True) -> list[str]:
    out: list[str] = []
    ids: dict[str, object] = {}
    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        i = el.get("id")
        if i is not None:
            if i in ids:
                out.append(f"repeated id: {i}")
            ids[i] = el
    for sec in root.iter(H + "section"):
        kind = sec.get("data-law")
        if kind in SMALL and sec.get("id"):
            up = sec.getparent()
            path = re.sub(r"~\d+$", "", sec.get("id"))
            base, _, last = path.rpartition("/")
            if up.tag == H + "section" and up.get("id") and base != up.get("id"):
                out.append(f"id does not extend its parent's: {sec.get('id')}")
            num = number(sec)
            if num is not None and designator("".join(num.itertext())).lower() != last.lower():
                out.append(f"id does not end with the printed number: {sec.get('id')}")
        elif kind in SMALL and not any(a.tag in (H + "blockquote", H + "aside") for a in sec.iterancestors()):
            if number(sec) is not None:
                out.append(f"level without an id: {kind}")
    for p in root.iter(H + "p"):
        if "data-cont" in p.attrib:
            prev = p.getprevious()
            if prev is None:
                out.append("data-cont follows nothing: " + "".join(p.itertext())[:40])
    if links:
        for a in root.iter(H + "a"):
            h = a.get("href") or ""
            if h.startswith("#") and h[1:] not in ids and re.split(r":(?=[a-z])", h[1:])[0] not in ids:
                out.append(f"link reaches nothing: {h}")
    for op in root.iter(H + "span"):
        if op.get("data-law") != "op":
            continue
        have = {x.get("data-law") for x in op.iter(H + "q", H + "a", H + "span")}
        n = op.getparent().getnext()
        while n is not None and n.tag == H + "aside":
            n = n.getnext()
        if n is not None and n.tag == H + "blockquote" and n.get("data-law") == "new":
            have.add("new")
        missing = [x for x in NEEDS.get(op.get("data-op"), ()) if x not in have]
        if missing and not (missing == ["old"] and op.get("data-target")):
            out.append(f"operation without {' or '.join(missing)}: {op.get('data-op')}: " + "".join(op.itertext())[:60])
    return out
