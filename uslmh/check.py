"""The rules the RELAX NG schema cannot state.

    python -m uslmh check FILE…

1. An `id` occurs once.
2. The `id` of a level below a section is its parent's `id`, a slash, and the
   designator its number prints; a level with a heading and no number has
   `:under(…)` in place of the slash and the designator. Text set in notes and quotations has no path.
3. A link inside the document reaches an `id`, or a part named by a path (`:lead`).
4. An operation holds what its `type` calls for.
5. `data-cont` follows a block.
6. An entry of a table of contents and the level it links to have the same kind and number.
"""

from __future__ import annotations

import re

from .ids import SMALL, designator
from .names import H, U, is_heading, law

NEEDS = {"strike": ("old",), "replace": ("old", "new"), "insert": ("new",), "redesignate": ("old", "new"),
         "restate": ("new",), "repeal": ()}


def number(sec):
    for c in sec[:2]:
        if law(c) == "num":
            return c
        if is_heading(c) and len(c) and law(c[0]) == "num":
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
    for sec in root.iter(*(U + k for k in SMALL)):
        if sec.get("id"):
            up = sec.getparent()
            path = re.sub(r"~\d+$", "", sec.get("id"))
            base, _, last = path.rpartition("/")
            if (law(up) in SMALL or law(up) in ("section", "level")) and up.get("id") and base != up.get("id"):
                out.append(f"id does not extend its parent's: {sec.get('id')}")
            num = number(sec)
            if num is not None and designator("".join(num.itertext())).lower() != last.lower():
                out.append(f"id does not end with the printed number: {sec.get('id')}")
        elif not any(a.tag == H + "blockquote" or law(a) in ("note", "notes", "sidenote", "footnote") for a in sec.iterancestors()):
            if number(sec) is not None:
                out.append(f"level without an id: {law(sec)}")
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
        for li in root.iter(H + "li"):
            a = li[0] if len(li) else None
            if li.get("data-kind") and a is not None and (a.get("href") or "").startswith("#"):
                to = ids.get(a.get("href")[1:])
                num = number(to) if to is not None else None
                if to is not None and (law(to) != li.get("data-kind") or "data-through" not in li.attrib and num is not None and len(a) and law(a[0]) == "num" and
                                       designator("".join(num.itertext())) != designator("".join(a[0].itertext()))):
                    out.append(f"entry links to another level: {''.join(li.itertext())[:40]} → {a.get('href')}")
    for op in root.iter(U + "op"):
        have = {law(x) for x in op.iter()}
        n = op.getparent().getnext()
        while n is not None and law(n) in ("sidenote", "footnote"):
            n = n.getnext()
        if n is not None and law(n) == "new":
            have.add("new")
        missing = [x for x in NEEDS.get(op.get("type"), ()) if x not in have]
        if missing and not (missing == ["old"] and op.get("target")):
            out.append(f"operation without {' or '.join(missing)}: {op.get('type')}: " + "".join(op.itertext())[:60])
    return out
