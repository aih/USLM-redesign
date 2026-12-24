"""What `chapeau`, `content` and `continuation` hold, and what their names say that position does not.

    python analysis/text_elements.py   → analysis/results/text-elements.json

For every level outside notes: the text blocks among its children, where they stand, how they end and begin, and
whether the law or an instruction speaks of them. The two copies of title 16, one in USLM 1 and one in USLM 2, are
compared provision by provision.
"""

from __future__ import annotations

import collections
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lxml import etree

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parent.parent)]
from corpus import GROUPS, ROOT  # noqa: E402
from uslmh.find import sentences  # noqa: E402
from uslmh.from_uslm import KIND, holds_blocks, kids, name  # noqa: E402
from uslmh.ids import designator  # noqa: E402

HUGE = etree.XMLParser(huge_tree=True)
NAMES = ("chapeau", "content", "continuation", "text")
SKIP = {"footnote", "page", "sidenote", "note"}
LANGUAGE = {
    "the matter preceding (a designated provision)": r"\b(?:matter|text|language|material|provisions?|phrase|clause) (?:immediately )?preceding (?:sub)?(?:paragraph|section|clause|item)",
    "the matter following (a designated provision)": r"\b(?:matter|text|language|material|phrase) (?:immediately )?following (?:sub)?(?:paragraph|section|clause|item)",
    "introductory matter": r"\bintroductory (?:matter|text|language|phrase|clause|sentence|portion)\b",
    "flush matter": r"\bflush (?:\w+ )?(?:matter|text|language|sentence|material|left|margin|\w+)\b",
    "chapeau": r"\bchapeau\b",
    "lead-in": r"\blead-?in\b",
    "undesignated matter": r"\bundesignated (?:matter|paragraph|sentence|text|provision|material)",
    "the first or a later sentence": r"\b(?:first|second|third|fourth|fifth|last|next to last) sentence\b",
    "inserting “(1)” or “(a)” before text": r"(?:inserting|adding) “\((?:1|a|A|i|I)\)[^”]{0,3}” (?:before|after|immediately)",
    "designating existing text": r"\bdesignating (?:the )?(?:existing|first|second|matter|undesignated|text|\w+ sentence)",
}


def words(el) -> str:
    out = el.text or ""
    for c in el:
        if isinstance(c.tag, str) and name(c) not in SKIP and "footnoteRef" not in (c.get("class") or ""):
            out += words(c)
        out += c.tail or ""
    return out


def tidy(el) -> str:
    return re.sub(r"\s+", " ", words(el)).strip()


def ending(s: str) -> str:
    s = re.sub(r"[”’\")\]]+$", "", s.rstrip())
    if re.search(r"[—–-]$", s):
        return "a dash"
    return {":": "a colon", ".": "a period", ";": "a semicolon", ",": "a comma"}.get(s[-1:], "a word" if s else "nothing")


def page(el) -> str:
    """The last page mark before an element."""
    p = next((x for x in el.iterancestors("{*}section")), el)
    p = next(iter(p.xpath("preceding::*[local-name()='page'][1]")), None) if el.getroottree().getroot().tag.endswith("statutesAtLarge") else None
    return "".join(p.itertext()).strip() if p is not None else ""


def number(level) -> str:
    num = next((c for c in kids(level) if name(c) == "num"), None)
    return designator("".join(num.itertext())) if num is not None else ""


def between(parts, i: int, t: str, count) -> None:
    """What the text between two lists does, and how the numbers go on after it."""
    following = next(k for k in parts[i:] if name(k) in KIND)
    first = next(k for k in parts if name(k) in KIND)
    if re.match(r"Fiscal year \d{4}:$", t):
        return count("a heading, and the numbers begin again")
    does = "begins the next list" if ending(t) in ("a dash", "a colon") else "belongs to the list above"
    sentence = "in the same sentence" if re.sub(r"^[“‘(\[\s]+", "", t)[:1].islower() else "as a new sentence"
    count(f"{does}, {sentence}")
    count("the numbers begin again" if number(following) == number(first) else
          "the numbers go on or change kind")


def study(job):
    group, path = job
    c, ex = collections.Counter(), collections.defaultdict(list)
    size = collections.Counter()

    def count(key, sample=None) -> None:
        c[key] += 1
        if sample is not None and len(ex[key]) < 5:
            ex[key].append(sample)

    for el in etree.parse(path, HUGE).getroot().iter():
        if not isinstance(el.tag, str):
            continue
        n = name(el)
        if n in NAMES:
            size[n] += 2 * len(n) + 5 + sum(len(k.split("}")[-1]) + len(v) + 4 for k, v in el.attrib.items())
        if n in ("chapeau", "content", "continuation", "p"):
            t = tidy(el) if not any(name(a) in ("note", "notes") for a in el.iterancestors()) and not (
                n == "p" and name(el.getparent()) in NAMES) else ""
            for k, rx in LANGUAGE.items():
                hits = re.findall(rx, t, re.I)
                c["language: " + k] += len(hits)
                if hits and len(ex["language: " + k]) < 4:
                    m = re.search(rx, t, re.I)
                    ex["language: " + k].append(t[max(0, m.start() - 60): m.end() + 60])
        if n not in KIND or any(name(a) in ("note", "notes") for a in el.iterancestors()):
            continue
        parts = [k for k in kids(el) if name(k) in NAMES or name(k) in KIND]
        levels = [i for i, k in enumerate(parts) if name(k) in KIND]
        where = el.get("identifier") or tidy(el)[:50]
        c["levels"] += 1
        c["levels with sublevels"] += bool(levels)
        c["levels with sublevels and text of their own"] += bool(levels) and len(levels) < len(parts)
        blocks = 0
        for i, k in enumerate(parts):
            if name(k) in KIND:
                continue
            blocks += 1
            place = "alone" if not levels else "before" if i < levels[0] else "after" if i > levels[-1] else "between"
            c[f"{place}: {name(k)}"] += 1
            expected = {"alone": "content", "before": "chapeau", "between": "continuation", "after": "continuation"}[place]
            t = tidy(k)
            if name(k) != expected:
                count("name differs from position", [where, name(k), place, t[:80]])
                kind = "a heading by fiscal year" if re.match(r"Fiscal year \d{4}:$", t) else \
                    "ends like a lead-in" if ending(t) in ("a dash", "a colon") else "ordinary text"
                count(f"name differs: {name(k)} {place}, {kind}", [where, page(k), t[:160]])
            if not t:
                c[f"{place}: empty"] += 1
                continue
            inner = [x for x in kids(k) if name(x) == "p"]
            if len(inner) > 1:
                count(f"{place}: more than one paragraph inside", [where, len(inner)])
            if place == "before":
                e = ending(t)
                c["before, ends with " + e] += 1
                s = sentences(t)
                if e == "a period":
                    count("before, all complete sentences", [where, t[:160]])
                elif len(s) > 1:
                    count("before, complete sentences and then a lead-in", [where, t[-200:]])
                else:
                    c["before, one lead-in"] += 1
            elif place == "alone":
                e = ending(t)
                c["alone, ends with " + e] += 1
                if e in ("a dash", "a colon"):
                    count("alone, ends like a lead-in: " + ("holds a block" if holds_blocks(k) else "nothing after it"), [where, t[-90:]])
            else:
                first = re.sub(r"^[“‘(\[\s]+", "", t)[:1]
                key = f"{place}, begins with " + ("a small letter" if first.islower() else "a capital" if first.isupper() else "a figure or mark")
                count(key, [where, t[:140]])
            if place == "between":
                between(parts, i, t, lambda kind: count("between: " + kind, [where, page(k), t[:140]]))
            c[f"text blocks, {place}"] += 1
        c["levels with more than one text block"] += blocks > 1
        if levels:
            leads = [k for i, k in enumerate(parts) if i < levels[0]]
            tails = [k for i, k in enumerate(parts) if i > levels[-1]]
            c["lists with a lead-in and matter after"] += bool(leads) and bool(tails)
        elif el.getparent() is not None and name(el.getparent()) in KIND:
            c["levels with no sublevel, inside another level"] += 1
            up = [name(x) for a in el.iterancestors() if name(a) in KIND and name(a) not in ("title", "chapter")
                  for x in kids(a) if name(x) in ("chapeau", "continuation")]
            c["… read with a lead-in or tail above them"] += bool(up)
    return group, c, dict(ex), size


def by_path(path: Path) -> dict:
    out: dict = {}
    for el in etree.parse(str(path), HUGE).getroot().iter():
        i = el.get("identifier") if isinstance(el.tag, str) else None
        if i and "/s" in i and name(el) in KIND and i not in out:
            out[i] = [(name(k), re.sub(r"\W+", "", words(k))) if name(k) in NAMES else ("level", "") for k in kids(el)
                      if name(k) in NAMES or name(k) in KIND]
    return out


def two_copies() -> dict:
    first = by_path(Path(os.environ.get("USC16_USLM1", ROOT / "usc16.xml")))
    second = by_path(ROOT / "usc16-v2.xml")
    c, ex = collections.Counter(), collections.defaultdict(list)
    for i in first.keys() & second.keys():
        a = {t: n for n, t in first[i] if t}
        b = {t: n for n, t in second[i] if t}
        c["provisions in both copies"] += 1
        for t in a.keys() & b.keys():
            c["text blocks with the same words"] += 1
            if a[t] != b[t]:
                c["of these, named differently"] += 1
                ex["named differently"].append([i, a[t], b[t], t[:60]])
    return {"counts": dict(c), "examples": {k: v[:12] for k, v in ex.items()}}


def main() -> None:
    out: dict = {"_comment": "Generated by analysis/text_elements.py."}
    jobs = sorted(((g, str(p)) for g, ps in GROUPS.items() for p in ps), key=lambda j: -Path(j[1]).stat().st_size)
    with ProcessPoolExecutor(4) as pool:
        copies = pool.submit(two_copies)
        for g, c, ex, size in pool.map(study, jobs):
            o = out.setdefault(g, {"counts": collections.Counter(), "bytes of the tags": collections.Counter(), "examples": {}})
            o["counts"].update(c)
            o["bytes of the tags"].update(size)
            for k, v in ex.items():
                o["examples"][k] = (o["examples"].get(k, []) + v)[:8]
        out["title 16 in USLM 1 and USLM 2"] = copies.result()
    for g in GROUPS:
        out[g]["counts"] = dict(sorted(out[g]["counts"].items()))
    (Path(__file__).parent / "results" / "text-elements.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
