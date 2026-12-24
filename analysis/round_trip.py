"""Convert USLM to the XHTML form and back, and compare the two USLM trees.

    python analysis/round_trip.py            → analysis/results/round-trip.json

Every section of the Code's titles, and of the laws and concurrent resolutions in
the corpus's Statutes at Large volumes, and every outermost heading of an
appropriations act is converted on its own (uslmh/from_uslm.py), its instructions grouped
(uslmh/instructions.py), checked (uslmh/check.py), converted back (uslmh/to_uslm.py)
and compared (uslmh/compare.py). Sizes are of the serialized
section in UTF-8, without namespace declarations.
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
from uslmh import check, compare, from_uslm, instructions, to_uslm  # noqa: E402

PARTS = 8
#: A section serialized alone carries declarations its file writes once.
NAMESPACE = re.compile(rb' xmlns(?::\w+)?="[^"]*"')
SCHEMA = Path(__file__).resolve().parent.parent / "schema" / "uslm-h.rng"


RESOLUTION = {"House Concurrent Resolution": "hconres", "Senate Concurrent Resolution": "sconres"}


def documents(root):
    """(document identifier, element) for each law, concurrent resolution or Code title in a file."""
    usc = root.get("identifier")
    if usc:
        yield usc, root
        return
    for law in root.iter("{*}pLaw"):
        meta = next(law.iter("{*}meta"), None)
        get = lambda k: (meta.findtext(f"{{*}}{k}") or "").strip() if meta is not None else ""  # noqa: E731
        yield f"/us/pl/{get('congress') or 0}/{get('docNumber') or 0}", law
    for res in root.iter("{*}resolution"):
        meta = next(res.iter("{*}meta"), None)
        get = lambda k: (meta.findtext(f"{{*}}{k}") or "").strip() if meta is not None else ""  # noqa: E731
        year = re.search(r"\d{4}", get("date"))
        # The first year of a Congress is odd; `meta` leaves the Congress out.
        congress = get("congress") or (str((int(year[0]) - 1787) // 2) if year else "0")
        yield f"/us/{RESOLUTION.get(get('type'), 'res')}/{congress}/{from_uslm.clean(get('docNumber')) or 0}", res


def units(el):
    """What is converted on its own: every section, and every outermost heading of appropriations outside a section."""
    for s in from_uslm.sections(el):
        yield "sections", s
    for a in el.iter("{*}appropriations"):
        if not any(from_uslm.name(x) in ("appropriations", "section", "quotedContent", "note", "notes") for x in a.iterancestors()):
            yield "appropriations", a


def study(job: tuple[str, int]) -> dict:
    path, part = job
    root = etree.parse(path, etree.XMLParser(huge_tree=True)).getroot()
    c, differ, unknown = collections.Counter(), collections.Counter(), collections.Counter()
    ops, problems = collections.Counter(), collections.Counter()
    samples: list = []
    invalid: list = []
    rng = etree.RelaxNG(etree.parse(str(SCHEMA)))
    i = 0
    for doc, el in documents(root):
        for unit, sec in units(el):
            i += 1
            if i % PARTS != part:
                continue
            art, unk = from_uslm.convert(sec, doc)
            unknown.update(unk)
            ops.update(instructions.annotate(art))
            problems.update(p.split(":")[0] for p in check.check(art, links=False))
            if not rng.validate(etree.fromstring(etree.tostring(art))):
                problems["not valid against schema/uslm-h.rng"] += 1
                invalid.append([sec.get("identifier") or doc, rng.error_log[0].message])
            back = to_uslm.convert(art)[0]
            diff = compare.differences(sec, back)
            if from_uslm.name(el) == "resolution":
                unit = "sections of concurrent resolutions"
            c[unit] += 1
            c["same: " + unit] += not diff
            differ.update(diff)
            if unit == "appropriations":
                continue  # The sections in one are measured on their own.
            source = NAMESPACE.sub(b"", etree.tostring(sec, with_tail=False, encoding="utf-8"))
            c["uslm bytes"] += len(source)
            c["xhtml bytes"] += len(NAMESPACE.sub(b"", etree.tostring(art[0], encoding="utf-8")))
            for k in ("id", "temporalId", "identifier", "class", "style"):
                c[f"uslm bytes of @{k}"] += sum(map(len, re.findall(rf' {k}="[^"]*"'.encode(), source)))
            c["uslm bytes of the tags of chapeau, content, continuation and p"] += sum(
                map(len, re.findall(rb"</?(?:chapeau|content|continuation|p)\b>?", source)))
            if diff and len(samples) < 6:
                samples.append([sec.get("identifier") or f"{doc} #{i}", diff])
    return {"counts": c, "differ": differ, "unknown": unknown, "operations": ops, "problems": problems, "samples": samples, "invalid": invalid[:4]}


def main() -> None:
    only = sys.argv[1:]
    jobs = [(g, p, k) for g, ps in GROUPS.items() for p in ps for k in range(PARTS) if not only or g in only]
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(study, [(str(p), k) for _, p, k in jobs]))
    dest = Path(__file__).parent / "results" / "round-trip.json"
    out: dict = json.loads(dest.read_text()) if only and dest.exists() else {}
    out["_comment"] = "Generated by analysis/round_trip.py."
    for g in GROUPS:
        if only and g not in only:
            continue
        total = {k: collections.Counter() for k in ("counts", "differ", "unknown", "operations", "problems")}
        samples: list = []
        invalid: list = []
        for (h, _, _), r in zip(jobs, results):
            if h == g:
                for k in total:
                    total[k].update(r[k])
                samples += r["samples"]
                invalid += r["invalid"]
        out[g] = {k: dict(v.most_common()) for k, v in total.items()} | {"samples": samples[:12], "invalid": invalid[:12]}
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
