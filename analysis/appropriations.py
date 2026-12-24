"""How appropriations acts and budget resolutions are marked up, and whether a citation of a heading reaches one place.

    python analysis/appropriations.py   → analysis/results/appropriations.json

For each Statutes at Large volume of the corpus: what `appropriations` elements hold and how they nest; the ids
uslmh/from_uslm.py gives them; the citations in each Act to a heading “in this Act” or “in this title”, looked up with
uslmh/find.py; and the levels of concurrent resolutions that hold figures for several fiscal years.
"""

from __future__ import annotations

import collections
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lxml import etree

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parent.parent)]
from corpus import GROUPS  # noqa: E402
from round_trip import documents  # noqa: E402
from uslmh import from_uslm  # noqa: E402
from uslmh.find import text, under  # noqa: E402
from uslmh.from_uslm import KIND, kids, name  # noqa: E402
from uslmh.ids import SMALL, slug  # noqa: E402
from uslmh.names import H, U, is_heading, law  # noqa: E402

RANK = {"major": 0, "intermediate": 1, "small": 2}
AMOUNT = re.compile(r"\$[\d,]+(?:\.\d+)?")
CITED = re.compile(r"\b(?:under|in) the (?:\w+ )?headings? ((?:“[^”]{3,200}”(?:,? (?:and|or|under the heading) |, )?)+)", re.I)
HERE = re.compile(r"\b(?:in|by|of) this (Act|title|division|chapter)\b", re.I)


def squeeze(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def quoted(el) -> bool:
    return any(name(a) in ("quotedContent", "note", "notes") for a in el.iterancestors())


def marked(root, c) -> None:
    """The `appropriations` elements as the file has them."""
    for el in root.iter("{*}appropriations"):
        if quoted(el):
            continue
        c["headings of appropriations"] += 1
        inner = {name(k) for k in kids(el)}
        up = el.getparent()
        if name(up) == "appropriations" and el.get("level") in RANK and up.get("level") in RANK:
            step = RANK[el.get("level")] - RANK[up.get("level")]
            c["inside another, " + ("printed smaller" if step > 0 else "printed the same size" if not step else "printed larger")] += 1
        own = [k for k in kids(el) if name(k) in ("content", "chapeau", "continuation", "text")]
        words = " ".join("".join(k.itertext()) for k in own)
        c["with text"] += bool(words.strip())
        c["a heading over other headings"] += "appropriations" in inner and not words.strip()
        c["with a paragraph break in the text"] += sum(name(p) == "p" for k in own for p in kids(k)) > 1
        c["with a proviso"] += "rovided" in words
        c["with a dollar amount"] += bool(AMOUNT.search(words))
        c["dollar amounts"] += len(AMOUNT.findall(words))
        c["with a line under the heading"] += "subheading" in inner
        c["with numbered levels inside"] += any(name(k) in SMALL for k in kids(el))


def cited(art, c, missed) -> None:
    """Citations of a heading in the same Act or title, by the heading alone and by the headings over it as well."""
    for p in art.iter(H + "p"):
        if any(a.tag == H + "blockquote" for a in p.iterancestors()):
            continue
        s = squeeze(text(p))
        for m in CITED.finditer(s):
            here = HERE.search(s[m.end(): m.end() + 25]) or HERE.search(s[max(0, m.start() - 25): m.start()])
            if not here:
                continue
            # An Act of several divisions says that “this Act” in a division is that division (Pub. L. 115-31, sec. 3).
            kind = {"act": "division"}.get(here[1].lower(), here[1].lower())
            scope = next((a for a in p.iterancestors() if law(a) == kind), art)
            names = re.findall(r"“([^”]+?)[,.]?”", m[1])
            chain = [w for n in names[:1] for w in n.split("—")]
            whole = under(scope, slug(names[0]))
            c["citations of a heading here"] += 1
            if len(whole) == 1:
                c["one place"] += 1
                continue
            found = [scope]
            for w in chain:
                found = [x for f in found for x in under(f, slug(w))]
            if len(chain) > 1 and len({id(x) for x in found}) == 1:
                c["one place, by the headings joined with a dash"] += 1
            elif whole:
                c["several places"] += 1
                same = {id(next((a for a in x.iterancestors() if law(a) in ("title", "division")), art)) for x in whole}
                c["several places, each in another title"] += len(same) == len(whole)
            else:
                c["no heading with those words"] += 1
                if len(missed) < 12:
                    missed.append([art.get("path"), m[1][:120]])


def years(root, out: dict) -> None:
    """Where a resolution on the budget gives figures by fiscal year: the names USLM has around the year."""
    for doc, el in documents(root):
        if name(el) != "resolution":
            continue
        shape: collections.Counter = collections.Counter()
        for x in el.iter():
            if isinstance(x.tag, str) and re.fullmatch(r"\s*Fiscal year \d{4}:\s*", "".join(x.itertext())) and not quoted(x) \
                    and not any(isinstance(k.tag, str) and "".join(k.itertext()).strip() for k in x):
                up = x.getparent()
                shape[f"{name(up)} > {name(x)}" if name(x) == "p" else f"{name(x)} of a {name(up)}"] += 1
        if sum(shape.values()) > 5:
            art, _ = from_uslm.convert(el, doc)
            out[doc] = {"USLM": dict(shape), "headed uslm-level": sum(
                1 for e in art.iter(U + "level") if ":under(fiscal-year-" in (e.get("id") or "").rsplit("/", 1)[-1])}


def study(path: str):
    c, missed, resolutions = collections.Counter(), [], {}
    root = etree.parse(path, etree.XMLParser(huge_tree=True)).getroot()
    marked(root, c)
    years(root, resolutions)
    for doc, el in documents(root):
        if next(el.iter("{*}appropriations"), None) is None:
            continue
        art, _ = from_uslm.convert(el, doc)
        ids = [e.get("id") for e in art.iter(U + "appropriation") if not any(a.tag == H + "blockquote" for a in e.iterancestors())]
        c["Acts and resolutions with them"] += 1
        c["without an id"] += sum(not i for i in ids)
        c["ids that repeat another and end in ~n"] += sum(bool(re.search(r"~\d+$", i or "")) for i in ids)
        last = collections.Counter(re.sub(r"~\d+$", "", (i or "").rsplit(":under(", 1)[-1]) for i in ids)
        c["headings no other in the Act has"] += sum(n == 1 for n in last.values())
        cited(art, c, missed)
    return Path(path).stem, dict(c), missed, resolutions


def main() -> None:
    paths = [str(p) for g in ("statutes-scanned", "statutes-converted") for p in GROUPS[g]]
    out: dict = {"_comment": "Generated by analysis/appropriations.py.", "all": collections.Counter()}
    with ProcessPoolExecutor(4) as pool:
        for vol, c, missed, resolutions in pool.map(study, paths):
            out["all"].update(c)
            out[vol] = {"counts": c, "not found": missed, "figures by fiscal year": resolutions}
    out["all"] = dict(sorted(out["all"].items()))
    (Path(__file__).parent / "results" / "appropriations.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
