"""Which USLM markup the published files use, and how much of it is derivable.

    python analysis/uslm_census.py            → analysis/results/uslm-census.json

Counts, per corpus group: elements, attributes with the elements that carry
them, parent/child pairs, @class and @role values, and the share of the file
that is style markup. Tests, per level: whether `chapeau`, `content` and
`continuation` follow from position, whether num/@value equals the last segment
of @identifier, whether @identifier equals the path its ancestors give, and
whether @temporalId does.
"""

from __future__ import annotations

import collections
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).parent))
from corpus import GROUPS  # noqa: E402

BIG = {
    "title": "t", "subtitle": "st", "chapter": "ch", "subchapter": "sch", "part": "pt",
    "subpart": "spt", "division": "d", "subdivision": "sd", "article": "art", "subarticle": "sart",
}
SMALL = ("subsection", "paragraph", "subparagraph", "clause", "subclause", "item", "subitem", "subsubitem")
LEVELS = set(BIG) | set(SMALL) | {"section", "level", "appropriations", "courtRule", "courtRules",
                                  "compiledAct", "reorganizationPlan", "reorganizationPlans"}
TEXTS = {"chapeau", "content", "continuation", "text"}
SKIP = {"num", "heading", "subheading", "sidenote", "footnote", "endnote", "ear", "page", "line",
        "note", "notes", "sourceCredit", "toc", "crossHeading", "statutoryNote", "editorialNote",
        "marker", "ref", "elided", "layout", "table", "endMarker", "figure"}


def name(el) -> str:
    return etree.QName(el).localname


def census(path: str) -> dict:
    out = collections.defaultdict(collections.Counter)
    tests = collections.Counter()
    size = Path(path).stat().st_size
    root = etree.parse(path, etree.XMLParser(huge_tree=True)).getroot()
    style_bytes = 0
    for el in root.iter():
        if not isinstance(el.tag, str):
            out["other"]["pi" if el.tag is etree.PI else "comment"] += 1
            continue
        n = name(el)
        out["elements"][n] += 1
        parent = el.getparent()
        if parent is not None and isinstance(parent.tag, str):
            out["pairs"][f"{name(parent)}>{n}"] += 1
        for a, v in el.attrib.items():
            a = etree.QName(a).localname
            out["attributes"][a] += 1
            out["attribute-on"][f"{n}@{a}"] += 1
            if a in ("style", "class"):
                style_bytes += len(a) + len(v.encode()) + 4
            if a == "id":
                tests["id-bytes"] += len(v) + 6
            if a in ("role", "status", "type", "topic"):
                out["values"][f"{n}@{a}={v}"] += 1
            if a == "class":
                for c in v.split():
                    out["class"][c] += 1
        if n == "pLaw":
            repeated_numbers(el, tests)
        if n in LEVELS:
            level(el, n, tests, out)
        if n == "quotedContent":
            before = (el.getprevious().tail if el.getprevious() is not None else el.getparent().text) or ""
            tests["quotedContent"] += 1
            tests["quotedContent-with-levels"] += any(
                isinstance(c.tag, str) and name(c) in LEVELS for c in el.iterdescendants())
            tests["quotedContent-text-after"] += bool((el.tail or "").strip())
            tests["quotedContent-text-before"] += bool(before.strip())
    return {
        "bytes": size, "style_bytes": style_bytes, "tests": dict(tests),
        **{k: dict(v) for k, v in out.items()},
    }


def repeated_numbers(law, tests) -> None:
    """Does a law use a section number twice, and do its divisions and titles tell the two apart?"""
    def value(e):
        num = next((c for c in e if isinstance(c.tag, str) and name(c) == "num"), None)
        return num.get("value") if num is not None else None

    keys = []
    for s in law.iter("{*}section"):
        up = [a for a in s.iterancestors()]
        if not any(name(a) == "quotedContent" for a in up):
            keys.append((value(s), tuple(value(a) for a in up if name(a) in ("division", "title"))))
    tests["laws"] += 1
    if len({k for k, _ in keys}) < len(keys):
        tests["laws-repeating-a-section-number"] += 1
        tests["laws-repeating-told-apart-by-division-and-title"] += len(set(keys)) == len(keys)


def level(el, n: str, tests, out) -> None:
    kids = [c for c in el if isinstance(c.tag, str)]
    names = [name(c) for c in kids]
    tests["levels"] += 1
    subs = [i for i, c in enumerate(names) if c in LEVELS]
    texts = [i for i, c in enumerate(names) if c in TEXTS]
    # The rule: text before the first sublevel is a chapeau, text after one is a
    # continuation, and text of a level without sublevels is content.
    for i in texts:
        want = "content" if not subs else ("chapeau" if i < subs[0] else "continuation")
        got = names[i]
        tests["text-blocks"] += 1
        tests["text-blocks-by-position"] += want == got
        if want != got:
            out["position-misses"][f"{got} where {want}"] += 1
    if subs and texts:
        tests["levels-introducing-a-list"] += 1
    if len([i for i in texts if subs and i > subs[0]]) > 1:
        tests["levels-with-two-continuations"] += 1
    if subs and any(subs[0] < i < subs[-1] for i in texts):
        tests["levels-with-text-between-sublevels"] += 1
    kinds = {names[i] for i in subs}
    if len(kinds) > 1:
        tests["levels-with-mixed-children"] += 1
    for k in kinds:
        out["nesting"][f"{n}>{k}"] += 1
    num = next((c for c in kids if name(c) == "num"), None)
    if num is None:
        tests["levels-without-num"] += 1
        out["unnumbered"][n] += 1
    ident = el.get("identifier")
    if num is not None and num.get("value") is not None:
        value = num.get("value")
        tests["num-value"] += 1
        text = "".join(num.itertext())
        # Reading the designator back out of the printed number.
        got = printed_value(text, n)
        tests["num-value-from-text"] += got.lower() == value.lower()
        if ident:
            tests["num-value-and-identifier"] += 1
            seg = ident.rsplit("/", 1)[-1]
            bare = seg[len(prefix(n)):] if seg.startswith(prefix(n)) else seg
            tests["num-value-is-last-segment"] += bare == value
    if ident and el.getparent() is not None:
        up = next((a for a in el.iterancestors() if a.get("identifier") and name(a) in LEVELS), None)
        if up is not None:
            tests["identifier-with-ancestor"] += 1
            base, _, seg = ident.rpartition("/")
            if base == up.get("identifier"):
                tests["identifier-is-parent-plus-segment"] += 1
            elif n == "section":
                tests["identifier-section-restarts"] += 1
        if el.get("temporalId"):
            tests["temporalId-with-identifier"] += 1
            tail = re.sub(r"^/us/[a-z]+/[^/]+/", "", ident).replace("/", "_")
            tests["temporalId-is-identifier-path"] += tail == el.get("temporalId")


def prefix(n: str) -> str:
    return "s" if n == "section" else BIG.get(n, "")


def printed_value(text: str, n: str) -> str:
    text = re.sub(r"[“”\"\[\]\s\u202f\u00a0]+", " ", text).strip()
    text = re.sub(r"^(?:SEC(?:TION|S)?\.?|§+|TITLE|SUBTITLE|CHAPTER|SUBCHAPTER|PART|SUBPART|DIVISION|"
                  r"SUBDIVISION|ARTICLE|SUBARTICLE|RULE)\s*", "", text, flags=re.I)
    return text.strip(" .—–-:;,()")


def merge(results: list[dict]) -> dict:
    total: dict = {"files": len(results), "bytes": 0, "style_bytes": 0}
    for r in results:
        for k, v in r.items():
            if isinstance(v, int):
                total[k] = total.get(k, 0) + v
            else:
                c = total.setdefault(k, collections.Counter())
                c.update(v)
    for k, v in total.items():
        if isinstance(v, collections.Counter):
            top = {"pairs": 400, "class": 120, "values": 200, "attribute-on": 400}.get(k)
            total[k] = dict(v.most_common(top))
    return total


def main() -> None:
    jobs = [(g, p) for g, paths in GROUPS.items() for p in paths]
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(census, [str(p) for _, p in jobs]))
    out = {"_comment": "Generated by analysis/uslm_census.py."}
    for g in GROUPS:
        out[g] = merge([r for (h, _), r in zip(jobs, results) if h == g])
        out[g]["files"] = [p.name for p in GROUPS[g]]
    dest = Path(__file__).parent / "results" / "uslm-census.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
