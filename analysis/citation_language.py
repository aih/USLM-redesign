"""How statutes and the Code refer to other provisions, counted.

    python analysis/citation_language.py     → analysis/results/citation-language.json

Reads the text of every level (chapeau, content, continuation, heading) with
marginal notes, footnotes, page markers, source credits and editorial notes
left out. A phrase is counted once where it begins. Categories overlap: "the
second sentence of section 5(a)" is a pinpoint, a chain and a sentence.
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
from uslm_census import LEVELS, SMALL, name  # noqa: E402

DROP = {"sidenote", "footnote", "endnote", "page", "note", "notes", "sourceCredit", "toc", "num",
        "layout", "table", "meta", "preface", "ear", "line", "figure", "img", "math"}
BLOCK = "\u2ff0"  # stands for a quoted block of provisions

BIG_WORDS = "title|subtitle|chapter|subchapter|part|subpart|division|subdivision|article"
SMALL_WORDS = "subsection|paragraph|subparagraph|clause|subclause|item|subitem"
PAREN = r"\([0-9A-Za-z]{1,7}\)"
SECNUM = r"[0-9]+[A-Za-z]{0,3}(?:[-–][0-9]+[A-Za-z]{0,3})*(?![0-9,]*\.\d)"
JOIN = r"(?:, and |, or |, | and | or | through | to |–)"
SEC = rf"(?P<%s>(?:[Ss]ections?|§§?) {SECNUM}(?:{PAREN})*(?:{JOIN}(?:{SECNUM})(?:{PAREN})*|{JOIN}{PAREN}+)*)"
SUB = rf"(?:[Ss]ub|[Pp]ara|[Cc]lau|[Ii]te)(?:section|paragraph|graph|clause|se|m|item)s?"
SMALLPIN = rf"(?:{SMALL_WORDS}|{'|'.join(w.capitalize() for w in SMALL_WORDS.split('|'))})s? {PAREN}(?:{PAREN})*(?:{JOIN}{PAREN}(?:{PAREN})*)*"
SECPIN = rf"(?:[Ss]ections?|§§?) {SECNUM}(?:{PAREN})*(?:{JOIN}(?:{SECNUM}(?:{PAREN})*|{PAREN}(?:{PAREN})*))*"
BIGPIN = rf"(?:{BIG_WORDS}|{'|'.join(w.capitalize() for w in BIG_WORDS.split('|'))})s? (?:[IVXLC]+|[0-9]+[A-Z]{{0,2}}|[A-Z]{{1,2}})\b(?:{JOIN}(?:[IVXLC]+|[0-9]+[A-Z]{{0,2}}|[A-Z]{{1,2}})\b)*"
PIN = rf"(?:{SMALLPIN}|{SECPIN}|{BIGPIN})"
SELF = r"(?:this|such|that|said) (?:section|subsection|paragraph|subparagraph|clause|subclause|title|subtitle|chapter|subchapter|part|subpart|division|Act|Code|joint resolution|article)\b"
CHAIN = re.compile(rf"(?P<chain>{PIN}(?:(?:,? of |, |,? in ){PIN})*)(?P<tail>,? (?:of|to|in) (?:{SELF}|the (?:[A-Z][^.;:()“”]{{2,120}}?(?:Act|Code|Amendments|Resolution|Law)\b(?: of \d{{4}})?|Act (?:of|entitled|approved)|Constitution)|Public Law \d+[–-]\d+|Pub\. L\. \d+[–-]\d+|title \d+[A-Za-z]?, United States Code))?")
PINRE = re.compile(PIN)

#: Phrases that name part of a provision that has no designator of its own.
PARTS = {
    "sentence": r"\b(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|penultimate|next to the last|\w+teenth) (?:\w+ )?sentences?\b",
    "matter preceding": r"\b(?:matter|language|text|material|portion|part) (?:immediately )?(?:preceding|before|that precedes)\b",
    "matter following": r"\b(?:matter|language|text|material|portion|part) (?:immediately )?(?:following|after|that follows)\b",
    "flush matter": r"\bflush\b[^.;]{0,30}(?:matter|text|language|sentence|left)|\b(?:matter|text|language|sentence)[^.;]{0,20}\bflush\b",
    "undesignated": r"\bundesignated (?:\w+ )?(?:paragraph|matter|text|subsection|provision|sentence|clause|material|language)",
    "ordinal paragraph": r"\b(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|\w+teenth) (?:full |complete |unnumbered |undesignated )?(?:sub)?paragraphs?\b",
    "ordinal clause": r"\b(?:first|second|third|fourth|fifth|last) clause\b",
    "proviso": r"\bprovisos?\b",
    "heading": r"\bheadings?\b(?! note)",
    "under the heading": r"\bunder the (?:\w+ )?(?:headings?|heads?|captions?|paragraphs? (?:entitled|headed))\b",
    "section designation": r"\b(?:section|subsection|paragraph|subparagraph) designations?\b",
    "definition of a term": r"\bdefinitions? of (?:the terms? )?“|\bthe terms? “[^”]+”(?: and “[^”]+”)? (?:as defined )?in (?:section|subsection|paragraph)",
    "defined in": r"\b(?:as |term is |terms are |is |are )?defined (?:in|under|by) (?:section|subsection|paragraph|subparagraph|clause|title|chapter|this|such|the)\b",
    "table of contents": r"\btables? of (?:contents|sections|chapters|parts|subchapters|titles)\b|\b(?:chapter|section|part) analysis\b",
    "item relating to": r"\bitems? relating to\b",
    "punctuation": r"\bthe (?:final |last )?(?:period|semicolon|comma|colon|dash|em dash|closing quotation marks?)\b(?= at the end| and (?:inserting|adding|all)|,? (?:the )?(?:first|second|last) place|[;,.]|$)",
    "table or schedule": r"\bin the (?:table|schedule)\b",
    "page and line": r"\b[Pp]age \d+, (?:line|after|before|strike)",
}
SELFS = {
    "this section and below": r"\bthis (?:section|subsection|paragraph|subparagraph|clause|subclause)\b",
    "this Act or a level above a section": r"\bthis (?:Act|title|subtitle|chapter|subchapter|part|subpart|division|joint resolution|resolution)\b",
    "such or said": r"\b(?:such|said|that) (?:section|subsection|paragraph|subparagraph|clause|title|chapter|part|Act)\b",
    "preceding or following provision": r"\b(?:preceding|foregoing|following|succeeding) (?:sections?|subsections?|paragraphs?|subparagraphs?|clauses?|sentences?|provisions?)\b",
}
OUTSIDE = {
    "U.S.C.": r"\b\d+ (?:U\. ?S\. ?C\.|USC) ",
    "title n, United States Code": r"\b[Tt]itle \d+[A-Z]?(?:,| of the) United States Code",
    "Public Law": r"\b(?:Public Law|Pub\. L\.) (?:No\. )?\d+",
    "Stat.": r"\b\d+[A-Z]? Stat\. ",
    "Act of [date]": r"\bAct (?:of|approved) (?:January|February|March|April|May|June|July|August|September|October|November|December)\b",
    "named Act": r"\b(?:the|of) (?:[A-Z][\w’'-]*,? (?:(?:of|and|the|for|to|in|on|with|from) )*){1,12}Act\b",
    "C.F.R.": r"\b\d+ (?:C\. ?F\. ?R\.|CFR)|Code of Federal Regulations",
    "et seq.": r"\bet seq\b",
}
ACTIONS = {
    "is amended": r"\b(?:is|are) (?:further |hereby |each )?(?:further )?amended\b",
    "amended to read as follows": r"\bamended (?:so as )?to read\b|\bto read as follows\b",
    "striking": r"\bstrik(?:ing|e|es)\b(?: out)?",
    "inserting": r"\binsert(?:ing|s|ed)?\b",
    "adding": r"\badd(?:ing|ed)?\b(?=[^.;]{0,60}(?:the following|new|at the end|thereto|after))",
    "redesignating": r"\bre(?:designat|number|letter)(?:ing|ed|e)\b",
    "repealed": r"\brepeal(?:ed|ing)?\b",
    "transferring or moving": r"\b(?:transferring|moving)\b(?=[^.;]{0,60}(?:paragraph|subsection|section|ems?|clause|so as))",
    "at the end": r"\bat the end\b(?=[^.;]{0,30}(?:thereof|of|the following|,|\())",
    "each place it appears": r"\b(?:each|every) (?:place|time|instance)\b|\bboth places\b|\bwherever (?:it|they|such)\b",
    "nth place it appears": r"\b(?:first|second|third|last) (?:place|time|instance)\b",
    "after or before quoted text": r"\b(?:after|before|following|preceding) “",
    "through quoted text": r"\bthrough (?:“|“?the (?:period|semicolon|end))|\ball that follows\b",
    "as amended by this Act": r"\bas (?:so )?(?:amended|added|redesignated|designated|inserted)(?: and \w+)? by\b|\bas so (?:amended|redesignated|designated|added)\b",
}
#: A block is amending text when it, or a lead-in above it, says so.
AMENDING = re.compile(r"\b(?:is|are|be) (?:\w+ )?(?:further |hereby )?amended\b|\bby (?:striking|inserting|adding|amending|"
                      r"redesignating|deleting)\b|\bstrik(?:e|ing) out\b")
FAMILIES = {"parts": PARTS, "self": SELFS, "outside": OUTSIDE, "actions": ACTIONS}
COMPILED = {f: {k: re.compile(v) for k, v in d.items()} for f, d in FAMILIES.items()}


def flatten(el) -> tuple[str, list[tuple[int, int]]]:
    """The element's text, and the spans its `ref` elements with an href cover."""
    parts: list[str] = []
    spans: list[tuple[int, int]] = []
    size = 0

    def put(s: str | None) -> None:
        nonlocal size
        if s:
            s = re.sub(r"\s+", " ", s.replace("\u00ad", ""))
            if parts and parts[-1].endswith(" ") and s.startswith(" "):
                s = s[1:]
            parts.append(s)
            size += len(s)

    def walk(e) -> None:
        put(e.text)
        for c in e:
            if isinstance(c.tag, str):
                n = name(c)
                if n == "quotedContent" and any(isinstance(d.tag, str) and name(d) in LEVELS
                                                for d in c.iterdescendants()):
                    put(BLOCK)
                elif n in LEVELS or n in DROP or (n == "ref" and "footnoteRef" in (c.get("class") or "")):
                    pass
                elif n == "ref" and c.get("href"):
                    start = size
                    walk(c)
                    spans.append((start, size))
                else:
                    walk(c)
            put(c.tail)

    walk(el)
    return "".join(parts), spans


def words(kind: str) -> str:
    return "section" if "§" in kind else kind.lower().rstrip("s")


def split_pin(pin: str) -> tuple[str, list[str]]:
    kind, _, rest = pin.partition(" ")
    return words(kind), re.split(JOIN, rest)


def study(path: str) -> dict:
    out = collections.defaultdict(collections.Counter)
    examples: dict[str, list[str]] = collections.defaultdict(list)
    c = out["totals"]
    root = etree.parse(path, etree.XMLParser(huge_tree=True)).getroot()
    for el in root.iter("{*}chapeau", "{*}content", "{*}continuation", "{*}heading"):
        up = el.getparent()
        if up is None or name(up) not in LEVELS or any(name(a) in ("note", "notes") for a in el.iterancestors()):
            continue
        text, spans = flatten(el)
        if not text.strip():
            continue
        c["text blocks"] += 1
        c["characters"] += len(text)
        lead = " ".join("".join(k.itertext()) for a in up.iterancestors() for k in a.iterchildren("{*}chapeau"))
        amends = bool(AMENDING.search(text) or AMENDING.search(lead))
        c["amending text blocks"] += amends
        for fam, table in COMPILED.items():
            if fam == "actions" and not amends:
                continue
            if fam == "parts":
                fam = "parts, amending text" if amends else "parts, other text"
            for key, rx in table.items():
                for m in rx.finditer(text):
                    out[fam][key] += 1
                    ex = examples[f"{fam}/{key}"]
                    if len(ex) < 4 and len(text) > 40:
                        ex.append(text[max(0, m.start() - 70): m.end() + 70].strip())
        for m in CHAIN.finditer(text):
            chain(m, text, spans, el, out, examples)
        relative(el, up, text, out)
        shape(el, out)
    return {"counts": {k: dict(v) for k, v in out.items()}, "examples": dict(examples)}


def chain(m, text, spans, el, out, examples) -> None:
    c = out["chains"]
    pins = [split_pin(p) for p in PINRE.findall(m.group("chain"))]
    c["all"] += 1
    levels = sum(1 + len(re.findall(PAREN, d[0])) if k == "section" else max(1, len(re.findall(PAREN, d[0])))
                 for k, d in pins)
    out["levels named"][str(min(levels, 9))] += 1
    out["pins in chain"][str(min(len(pins), 6))] += 1
    out["first pin"][pins[0][0]] += 1
    if len(pins) > 1:
        out["pin order"][" of ".join(k for k, _ in pins[:4])] += 1
        joined = " of " in m.group("chain")
        c["chain, inner first (paragraph (1) of section 5)" if joined else
          "chain, outer first (section 5, paragraph (1))"] += 1
        if not joined and len(examples["outer first"]) < 12:
            examples["outer first"].append(text[max(0, m.start() - 50): m.end() + 60])
    if any(len(d) > 1 for _, d in pins):
        c["names several provisions"] += 1
        c["names a range"] += bool(re.search(r" through | to |–\(", m.group("chain")))
    tail = m.group("tail")
    if tail is None:
        key = "none"
    elif re.search(r"\b(?:this|such|that|said) ", tail):
        key = "this, such, that or said"
    elif "United States Code" in tail:
        key = "title n, United States Code"
    elif "Public Law" in tail or "Pub. L." in tail:
        key = "Public Law"
    else:
        key = "a named Act or Code"
    out["context after"][key] += 1
    covered = [s for s in spans if s[0] < m.end() and s[1] > m.start()]
    c["overlaps a ref"] += bool(covered)
    whole = any(s[0] <= m.start() + 1 and s[1] >= m.end("chain") - 1 for s in covered)
    c["inside one ref"] += whole


def shape(el, out) -> None:
    """The verbs and quoted operands of an instruction, in order, as USLM marks them."""
    seq = []
    for e in el.iter():
        if isinstance(e.tag, str):
            n = name(e)
            if n == "amendingAction":
                seq.append(e.get("type"))
            elif n in ("quotedText", "quotedContent"):
                seq.append({"quotedText": "“text”", "quotedContent": "[block]"}[n])
    if set(seq) & {"delete", "insert", "add", "redesignate", "repeal", "substitute"}:
        out["instruction shapes"][" ".join(seq)] += 1


REL = re.compile(rf"\b(?P<kind>{SMALL_WORDS}) (?P<num>\([0-9A-Za-z]{{1,7}}\))(?P<rest>(?:\([0-9A-Za-z]{{1,7}}\))*)"
                 rf"(?! ?(?:,|or|and|through)? ?\(|,? of (?!this)|,? in )")


def relative(el, up, text, out) -> None:
    """A bare `paragraph (2)` in the Code: does the tree around it hold one?"""
    if not up.get("identifier"):
        return
    if any(name(a) == "quotedContent" for a in el.iterancestors()):
        return
    c = out["relative references"]
    for m in REL.finditer(text):
        c["all"] += 1
        want, num = m["kind"], m["num"][1:-1]
        node, hit, loose = up, None, None
        while node is not None and name(node) in LEVELS:
            for kid in node:
                if not isinstance(kid.tag, str) or name(kid) not in SMALL:
                    continue
                n = next((x for x in kid if isinstance(x.tag, str) and name(x) == "num"), None)
                if n is not None and n.get("value") == num:
                    loose = loose if loose is not None else kid
                    if name(kid) == want and hit is None:
                        hit = kid
            if hit is not None or name(node) == "section":
                break
            node = node.getparent()
        for seg in re.findall(r"\((\w+)\)", m["rest"]) if hit is not None else []:
            hit = next((k for k in hit if isinstance(k.tag, str) and name(k) in SMALL
                        and any(name(x) == "num" and x.get("value") == seg for x in k if isinstance(x.tag, str))), None)
            if hit is None:
                break
        c["resolved by level name and designator"] += hit is not None
        c["resolved by designator alone"] += loose is not None
        if hit is not None and loose is not None and not m["rest"] and loose is not hit:
            c["designator alone finds another provision"] += 1


def main() -> None:
    jobs = [(g, p) for g, paths in GROUPS.items() for p in paths]
    jobs.sort(key=lambda j: -j[1].stat().st_size)
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(study, [str(p) for _, p in jobs]))
    out: dict = {"_comment": "Generated by analysis/citation_language.py.", "examples": {}}
    for g in GROUPS:
        merged = collections.defaultdict(collections.Counter)
        for (h, _), r in zip(jobs, results):
            if h == g:
                for k, v in r["counts"].items():
                    merged[k].update(v)
                for k, v in r["examples"].items():
                    out["examples"].setdefault(k, {}).setdefault(g, [])
                    out["examples"][k][g] = (out["examples"][k][g] + v)[:6]
        out[g] = {k: dict(v.most_common(40)) for k, v in merged.items()}
    dest = Path(__file__).parent / "results" / "citation-language.json"
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
