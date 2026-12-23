"""Versions of a provision: which release its wording dates from.

    stamp(new, old)              mark each level of `new` with the release its wording first appeared in
    version(doc, "s45f/c/5")     the version's name: /us/usc/t16/s45f/c/5@119-102
    holds(doc, path, "119-99")   whether this file's wording is also the wording at an earlier release

`uslm-doc` has the `release` it is and `history`, the first release it was compared
with. `since` on a level is the release in which the level's own wording last
changed: its number, heading, text blocks, and the list of levels in it. A level
without `since` has the value of the level around it, and the outermost has
`history`. The version of a whole provision is the latest `since` inside it.

Notes and source credits are not part of the wording. `uslm-notes` and
`uslm-source-credit` have a `since` of their own.
"""

from __future__ import annotations

import hashlib
import re

from .find import is_level, level, text
from .names import H, is_heading, law

APART = ("notes", "note", "source-credit")


def order(release: str) -> tuple:
    """A sort key for a release point: 119-102not101 comes before 119-102, and 118-22u1 after 118-22."""
    m = re.fullmatch(r"(\d+)-(\d+)((?:not\d+)*)(?:u(\d+))?", release)
    if not m:
        raise ValueError(f"not a release point: {release}")
    left_out = m[3].count("not")
    return int(m[1]), int(m[2]), -left_out, int(m[4] or 0)


def _digest(s: str) -> str:
    return hashlib.sha256(re.sub(r"\s+", "", s).encode()).hexdigest()[:16]


def _apart(el) -> bool:
    return law(el) in APART


def own(sec) -> str:
    """The wording of a level without that of the levels in it, whose ids stand in their place."""
    out = []
    for c in sec:
        if not isinstance(c.tag, str) or _apart(c):
            continue
        out.append("\x01" + c.get("id") if is_level(c) and c.get("id") else text(c))
    return _digest("\x02".join(out))


def _whole(sec) -> str:
    """The wording of a level and of all in it, without its own number: what a renumbering keeps."""
    parts = []
    for c in sec:
        if not isinstance(c.tag, str) or law(c) == "num" or _apart(c):
            continue
        if is_heading(c) and len(c) and law(c[0]) == "num":
            parts.append(c[0].tail or "")
            parts.extend(text(x) + (x.tail or "") for x in c[1:])
        else:
            parts.append(text(c))
    return _digest("".join(parts))


def _levels(doc):
    """(level, the id'd level around it or None), outermost first."""
    def walk(el, up):
        for c in el:
            if not isinstance(c.tag, str) or _apart(c) or c.tag == H + "blockquote":
                continue
            here = c if is_level(c) and c.get("id") else None
            if here is not None:
                yield here, up
            yield from walk(c, here if here is not None else up)
    yield from walk(doc, None)


def _asides(doc):
    """(key, element) for each block of notes and each source credit, by the level that holds it."""
    seen: dict = {}
    for lv in (doc, *(x for x, _ in _levels(doc))):
        for c in lv:
            if isinstance(c.tag, str) and _apart(c):
                k = (lv.get("id"), law(c))
                seen[k] = seen.get(k, 0) + 1
                yield (*k, seen[k]), c


def since(doc) -> dict[str, str]:
    """The release each level's own wording dates from, by id."""
    out: dict = {}
    start = doc.get("history") or doc.get("release")
    for lv, up in _levels(doc):
        out[lv.get("id")] = lv.get("since") or (out[up.get("id")] if up is not None else start)
    return out


def stamp(new, old=None) -> dict[str, int]:
    """Write `since` and `was` in `new`, reading them from `old`, the release before it.

    Without `old`, `new` begins the history. Returns the count of levels by what happened to them.
    """
    release = new.get("release")
    if release is None:
        raise ValueError("the document has no release")
    for lv, _ in _levels(new):
        lv.attrib.pop("since", None)
    if old is None:
        new.set("history", release)
        return {}
    if order(old.get("release")) >= order(release):
        raise ValueError(f"{old.get('release')} is not before {release}")
    start = old.get("history") or old.get("release")
    new.set("history", start)
    before = {lv.get("id"): lv for lv, _ in _levels(old)}
    dates = since(old)
    now = {lv.get("id"): lv for lv, _ in _levels(new)}
    # What each path held before and does not hold now, to be looked for under another number.
    gone: dict = {}
    for i, lv in before.items():
        if i not in now or own(lv) != own(now[i]):
            w = _whole(lv)
            if i not in now or w != _whole(now[i]):
                gone.setdefault(w, []).append(i)
    count = {"unchanged": 0, "changed": 0, "added": 0, "renumbered": 0, "removed": len(before.keys() - now.keys())}
    mine: dict = {}
    moved: dict = {}
    for lv, up in _levels(new):
        i = lv.get("id")
        prior = before.get(i)
        if prior is not None and own(prior) == own(lv):
            at, what = dates[i], "unchanged"
        else:
            at, what = release, "changed" if prior is not None else "added"
        if what != "unchanged":
            same = gone.get(_whole(lv), []) if gone else []
            if len(same) == 1 and same[0] != i:
                moved[i] = same[0]
                what = "renumbered"
                # A level that moved with the one around it is found through that one.
                if up is None or moved.get(up.get("id")) != same[0].rpartition("/")[0]:
                    lv.set("was", f"{same[0]}@{old.get('release')}")
        if prior is not None and what != "renumbered" and prior.get("was"):
            lv.set("was", prior.get("was"))
        count[what] += 1
        mine[i] = at
        if at != (mine[up.get("id")] if up is not None else start):
            lv.set("since", at)
    olds = dict(_asides(old))
    for key, el in _asides(new):
        prior = olds.get(key)
        same = prior is not None and _digest("".join(prior.itertext())) == _digest("".join(el.itertext()))
        at = (prior.get("since") or start) if same else release
        if at != start:
            el.set("since", at)
    return count


def split(path: str) -> tuple[str, str | None]:
    """`/us/usc/t16/s45f@119-99` → the path and the release."""
    base, _, at = path.partition("@")
    return base, at or None


def _latest(doc, sec) -> str:
    dates = since(doc)
    ids = [e.get("id") for e, _ in _levels(doc) if e is sec or sec in e.iterancestors()]
    return max((dates[i] for i in ids), key=order)


def version(doc, path: str) -> str | None:
    """The name of the version of a provision that this document has."""
    base, _ = split(path)
    rel = base[len(doc.get("path")):].lstrip("/") if base.startswith(doc.get("path")) else base
    sec = level(doc, rel)
    return None if sec is None else f"{doc.get('path')}/{sec.get('id')}@{_latest(doc, sec)}"


def holds(doc, path: str, release: str) -> bool | None:
    """True when the wording here is the wording at `release`, False when it is a later one.

    None when this document cannot tell: the release is after it, or before its history.
    """
    v = version(doc, path)
    if v is None or order(release) > order(doc.get("release")) or order(release) < order(doc.get("history") or doc.get("release")):
        return None
    return order(v.rpartition("@")[2]) <= order(release)
