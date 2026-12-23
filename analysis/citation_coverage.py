"""Does the format have a place for each kind of citation in the law, and does the converter fill it?

    python analysis/citation_coverage.py     → analysis/results/citation-coverage.json

1. Targets that name a part with no number (`:sentence(2)`, `:lead`, `:heading`): the
   operations of volumes 124, 131, 136 and 137 on titles 5, 15, 18, 26 and 42, looked up
   with uslmh/find.py in those titles as they stand at Public Law 119-154. Later laws
   have changed some of the provisions, so the counts are a floor.
2. Operations with no target, by the language of the section they are in.
3. Language that says more than which provision: a version, a table cell, a page and line.
   Counted by patterns in every group.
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
from corpus import CODE_V1, CONVERTED, GROUPS, ROOT  # noqa: E402
from round_trip import documents  # noqa: E402
from uslmh import from_uslm, instructions  # noqa: E402
from uslmh.find import find  # noqa: E402
from uslmh.names import U, law  # noqa: E402

HUGE = etree.XMLParser(huge_tree=True)
TITLES = {f"/us/usc/t{int(t)}" for t in CODE_V1}
LANGUAGE = {
    "a version: as in effect on or before a date": r"\bas (?:it |they )?(?:was |were )?(?:then )?in (?:effect|force)\b",
    "a version: as amended by, added by or redesignated by a provision":
        r"\bas (?:so )?(?:amended|added|redesignated|designated|inserted)(?: and \w+)? by (?:section|subsection|paragraph|this|Public|title|sub)",
    "the amendments a provision made": r"\bamendments? made by (?:section|subsection|paragraph|this|such|title|sub|clause|sections|subsections|paragraphs)\b",
    "a set with an exception: other than, except":
        r"\b(?:section|subsection|paragraph|title|chapter|Act)[^.;,]{0,40},? \(?(?:other than|except) (?:section|subsection|paragraph|subparagraph|clause|title|chapter)s?\b",
    "a table, or a row or column of one": r"\bin the (?:table|column|row)\b|\b(?:first|second|third|last) (?:column|row)\b",
    "a page and line": r"\b[Pp]age \d+, (?:in )?(?:line|after|before|strike)",
    "a clause or phrase with no number": r"\bthe (?:first|second|third|last) (?:undesignated )?(?:clause|phrase)\b(?! \()",
    "a successor provision": r"\bsuccessor (?:provision|section|statute|law|regulation)s?\b",
    "a provision of a state, foreign or tribal law": r"\b(?:State|foreign|tribal|Tribal) (?:law|statute)s?\b",
    "the Constitution": r"\b(?:article [IVX]+|amendment|clause \d+)[^.;]{0,40} (?:to|of) the Constitution\b",
    "a rule of court": r"\b[Rr]ules? \d+(?:\([a-z0-9]+\))* of the Federal Rules\b",
    "a regulation": r"\b\d+ (?:C\. ?F\. ?R\.|CFR)|Code of Federal Regulations",
    "an executive order or reorganization plan": r"\bExecutive [Oo]rder (?:No\. ?|Numbered )?\d+|\bReorganization Plan (?:No\. ?|Numbered )\w+",
}
PATTERNS = {k: re.compile(v) for k, v in LANGUAGE.items()}
WHY = (
    ("several provisions amended alike", re.compile(r"\b(?:sections|subsections|paragraphs|subparagraphs|clauses)\b[^.]{0,200}\b(?:are|each)\b", re.I)),
    ("an Act named without its number", re.compile(r"\b(?:Act|Code|Resolution)(?: of \d{4})?\b")),
    ("such section, such Act", re.compile(r"\b(?:[Ss]uch|[Tt]hat|[Ss]aid) (?:Act|section|title|Code|subsection|paragraph|chapter)")),
)


def operations(volume: int) -> tuple[list, dict, list]:
    parts, without, samples = [], collections.Counter(), []
    root = etree.parse(ROOT / f"STATUTE-{volume}.xml", HUGE).getroot()
    for doc, act in documents(root):
        for sec in from_uslm.sections(act):
            art, _ = from_uslm.convert(sec, doc)
            instructions.annotate(art)
            for op in art.iter(U + "op"):
                t = op.get("target")
                if t:
                    without["with a target"] += 1
                    if ":" in t and "/".join(t.split("/")[:4]) in TITLES:
                        parts.append((doc, t))
                    continue
                words = ""
                for a in reversed([op.getparent(), *op.getparent().iterancestors()]):
                    if law(a) and law(a) != "doc":
                        words += " ".join("".join(c.itertext()) for c in a if c.tag.endswith(("}p", "}h3", "}h2", "}h4")))[:600] + " "
                why = next((k for k, rx in WHY if rx.search(words)), "nothing named in the levels above")
                without[why] += 1
                if len(samples) < 40 and without[why] <= 6:
                    samples.append([why, doc, re.sub(r"\s+", " ", words)[:220]])
    return parts, without, samples


def look(job: tuple[str, list]) -> list:
    """(step, provision there, part there) for each target in one title."""
    title, targets = job
    root = etree.parse(ROOT / f"usc{title}.xml", HUGE).getroot()
    doc = f"/us/usc/t{int(title)}"
    where: dict = {}
    for el in root.iter("{*}section"):
        if el.get("identifier"):
            where.setdefault(re.sub(r"[\u2010-\u2015]", "-", el.get("identifier")), el)
    made: dict = {}
    out = []
    for act, t in targets:
        path, step = re.match(r"([^:]*)(:.*)$", t).groups()
        section = "/".join(path.split("/")[:5])
        if section not in where:
            out.append((step, False, False, act, t))
            continue
        if section not in made:
            made[section] = from_uslm.convert(where[section], doc)[0]
        art = made[section]
        there = any(e.get("id") == path[len(doc) + 1:] for e in art.iter())
        out.append((step, there, there and bool((find(art, t) or "").strip()), act, t))
    return out


def language(path: str) -> dict:
    c: collections.Counter = collections.Counter()
    ex: dict = {}
    for el in etree.parse(path, HUGE).getroot().iter("{*}content", "{*}chapeau", "{*}continuation", "{*}p"):
        if any(from_uslm.name(a) in ("p", "content", "chapeau", "continuation", "note", "notes", "sourceCredit") for a in el.iterancestors()):
            continue
        s = re.sub(r"\s+", " ", "".join(el.itertext()))
        for k, rx in PATTERNS.items():
            for m in rx.finditer(s):
                c[k] += 1
                if len(ex.setdefault(k, [])) < 2:
                    ex[k].append(s[max(0, m.start() - 70): m.end() + 60])
    return {"counts": c, "examples": ex}


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        texts = {g: [pool.submit(language, str(p)) for p in ps] for g, ps in GROUPS.items()}
        found = list(pool.map(operations, CONVERTED))
        parts = [p for f, _, _ in found for p in f]
        by_title: dict = collections.defaultdict(list)
        for act, t in parts:
            by_title[f"{int(t.split('/')[3][1:]):02}"].append((act, t))
        looked = [r for rs in pool.map(look, by_title.items()) for r in rs]
        out: dict = {"_comment": "Generated by analysis/citation_coverage.py.", "language": {}, "examples": {}}
        for g, fs in texts.items():
            total: collections.Counter = collections.Counter()
            for f in fs:
                total.update(f.result()["counts"])
                for k, v in f.result()["examples"].items():
                    out["examples"].setdefault(k, []).extend(v[:1])
            out["language"][g] = {k: total[k] for k in LANGUAGE}
    steps: dict = collections.defaultdict(collections.Counter)
    misses = []
    for step, there, part, act, t in looked:
        k = re.sub(r"\([^)]*\)", "(…)", step)
        steps[k]["targets"] += 1
        steps[k]["the provision is in the Code"] += there
        steps[k]["the part is in the provision"] += part
        if there and not part:
            misses.append([act, t])
    why: collections.Counter = collections.Counter()
    for _, w, _ in found:
        why.update(w)
    out["targets of a part with no number"] = {k: dict(v) for k, v in sorted(steps.items(), key=lambda x: -x[1]["targets"])}
    out["parts not found"] = misses[:25]
    out["operations by target"] = dict(why.most_common())
    out["examples with no target"] = [s for _, _, ss in found for s in ss][:40]
    (Path(__file__).parent / "results" / "citation-coverage.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
