"""The tables of contents in the corpus: where they stand, how they are marked, and whether they agree with the text.

    python analysis/tables_of_contents.py   → analysis/results/tables-of-contents.json

USLM marks a table of contents in four ways: `tocItem` rows of a `layout` (the Code in USLM 1), a flat run of
`referenceItem` (statutes), `referenceItem` in nested `groupItem` (the Code in USLM 2), and `index`. Each is read
here into the same entries: the kind of level, its number, its heading, and the page or first section beside it.

A table that stands in the law it describes is then compared with that law: for each entry, whether a level of that
kind and number is there and has that heading; for each level of a kind the table lists, whether it has an entry.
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
from uslmh.contents import entries, is_group, words  # noqa: E402
from uslmh.from_uslm import KIND, kids, name  # noqa: E402
from uslmh.ids import designator  # noqa: E402

HUGE = etree.XMLParser(huge_tree=True)
STATE = re.compile(r"\W*(?:repealed|omitted|transferred|renumbered|vacant|reserved)\b", re.I)


def plain(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def study(job: tuple[str, str]):
    group, path = job
    root = etree.parse(path, HUGE).getroot()
    c, ex = collections.Counter(), collections.defaultdict(list)
    kinds, headers, columns = collections.Counter(), collections.Counter(), collections.Counter()

    def count(key: str, sample=None) -> None:
        c[key] += 1
        if sample and len(ex[key]) < 6:
            ex[key].append(sample)

    for toc in root.iter("{*}toc", "{*}index"):
        above = [name(a) for a in toc.iterancestors()]
        rows = [r for r in entries(toc) if "head" not in r]
        level = next((a for a in toc.iterancestors() if name(a) in KIND), None)
        law = next((a for a in toc.iterancestors() if name(a) in ("pLaw", "resolution")), None)
        if "quotedContent" in above:
            place = "quoted in an amendment"
        elif name(toc) == "index" or level is None and law is None:
            place = "list or index of a volume"
        elif group.startswith("code"):
            place = "at the head of a " + name(level)
        elif level is not None and (name(level) == "section" or any(name(a) == "section" for a in level.iterancestors())):
            place = "in a section of the Act"
        else:
            place = "at the head of a " + name(level) if level is not None else "in the Act, outside a section"
        count("place: " + place)
        c["tables"] += 1
        c["entries"] += len(rows)
        c["entries: " + ("quoted" if "quotedContent" in above else "volume list" if place.startswith("list") else "in a law")] += len(rows)
        if "quotedContent" in above:
            c["quoted, entries: " + ("1" if len(rows) == 1 else "2 to 5" if len(rows) < 6 else "6 or more")] += 1
        for h in toc.iter("{*}headingItem", "{*}header"):
            if not is_group(h):
                headers[" | ".join(x for x in (words(k) for k in kids(h)) if x) or "(empty)"] += 1
        for r in rows:
            kinds[f"{r['kind'] or 'not stated'}"] += 1
            columns["number, heading" + (", page or first section" if r["target"] else "") if r["num"] and r["title"] else
                    "number" + (", page or first section" if r["target"] else "") if r["num"] else
                    "heading" + (", page or first section" if r["target"] else "")] += 1
            c["entries with a link"] += bool(r["link"])
            c["entries whose kind the markup states"] += r["stated"]
        listed = [r["kind"] for r in rows if r["kind"]]
        if len(set(listed)) > 1 and "quotedContent" not in above and not place.startswith("list"):
            c["tables of more than one kind of level"] += 1
            c["… that are flat in the markup"] += not any(r["depth"] for r in rows)
        if "quotedContent" in above or place.startswith("list") or not rows:
            continue
        scope = level
        if place == "in a section of the Act":
            # `SEC. 2. TABLE OF CONTENTS` lists the division or title it stands in, or the whole law.
            sec = level if name(level) == "section" else next(a for a in level.iterancestors() if name(a) == "section")
            scope = next((a for a in sec.iterancestors() if name(a) in KIND), law)
        elif level is None:
            scope = law
        if scope is None:
            continue
        body: dict = {}
        first: dict = {}
        order: list = []
        for e in scope.iter():
            if not isinstance(e.tag, str) or name(e) not in KIND or e is scope:
                continue
            if any(name(a) in ("quotedContent", "note", "notes") for a in e.iterancestors()):
                continue
            num = next((k for k in kids(e) if name(k) == "num"), None)
            head = next((k for k in kids(e) if name(k) == "heading"), None)
            if num is None or KIND[name(e)] not in set(listed):
                continue
            key = (KIND[name(e)], designator(words(num)).lower())
            if key not in body:
                order.append(key)
            body.setdefault(key, []).append((words(head), e.get("status")))
            s = next((x for x in e.iter("{*}section")), None)
            n = next((k for k in kids(s) if name(k) == "num"), None) if s is not None else None
            first.setdefault(key, designator(words(n)).lower() if n is not None else None)
        if not body:
            continue
        c["tables compared"] += 1
        got = set()
        last = -1
        ident = (scope.get("identifier") or (law.findtext(".//{*}docNumber") if law is not None else "") or "")
        for r in rows:
            if not r["kind"] or not r["num"]:
                c["compared: entry with no kind or number"] += 1
                continue
            key = (r["kind"], r["num"].lower())
            c["compared: entries"] += 1
            if key not in body:
                several = re.search(r"\.to\.|,|\.and\.", r["num"])
                count("compared: no such level in the text" + (": a range or list of levels" if several else ""), [ident, *key, r["title"][:80]])
                continue
            got.add(key)
            at = order.index(key)
            c["compared: out of order"] += at < last
            last = max(at, last)
            heads = [h for h, _ in body[key]]
            if r["title"] in heads or r["title"].rstrip(".") in [h.rstrip(".") for h in heads]:
                c["compared: the same heading"] += 1
            elif plain(r["title"]) in map(plain, heads):
                c["compared: the same words, other capitals or punctuation"] += 1
            elif STATE.match(r["title"]) and any(STATE.match(h) for h in heads):
                c["compared: both say repealed, omitted or transferred, in other words"] += 1
            else:
                count("compared: other words", [ident, *key, r["title"][:90], heads[0][:90]])
            if r["target"] and re.match(r"\d", r["target"]):
                same = first.get(key) == designator(r["target"]).lower()
                c["compared: number beside the entry is the level's first section"] += same
                c["compared: number beside the entry"] += 1
        full = [k for k in order if k not in got]
        c["compared: levels of the listed kinds"] += len(order)
        gone = [k for k in full if body[k][0][1] or STATE.match(body[k][0][0])]
        c["compared: levels with no entry"] += len(full)
        c["compared: levels with no entry: repealed, omitted or transferred"] += len(gone)
        full = [k for k in full if k not in gone]
        if full and len(ex["compared: levels with no entry"]) < 6:
            ex["compared: levels with no entry"].append([ident, *full[0], body[full[0]][0][0][:80]])
        c["tables that agree in every entry and every level in force"] += not full and all(
            (r["kind"], (r["num"] or "").lower()) in body and plain(r["title"]) in [plain(h) for h, _ in body[(r["kind"], r["num"].lower())]]
            for r in rows if r["num"] and r["kind"])
    return group, c, dict(ex), kinds, headers, columns


def main() -> None:
    out: dict = {"_comment": "Generated by analysis/tables_of_contents.py."}
    with ProcessPoolExecutor(4) as pool:
        for g, c, ex, kinds, headers, columns in pool.map(study, [(g, str(p)) for g, ps in GROUPS.items() for p in ps]):
            o = out.setdefault(g, {k: collections.Counter() for k in ("counts", "kinds", "column headings", "columns")} | {"examples": {}})
            for k, v in (("counts", c), ("kinds", kinds), ("column headings", headers), ("columns", columns)):
                o[k].update(v)
            for k, v in ex.items():
                o["examples"][k] = (o["examples"].get(k, []) + v)[:12]
    for g in GROUPS:
        for k in ("counts", "kinds", "column headings", "columns"):
            out[g][k] = dict(sorted(out[g][k].items())) if k == "counts" else dict(out[g][k].most_common(40))
    (Path(__file__).parent / "results" / "tables-of-contents.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
