"""The text a path names, in a document in the XHTML form.

    find(article, "s4/a/2")                  a level
    find(article, "s4/a:lead")               its text before the first level inside it
    find(article, "s4/a:after(2)")           its text after paragraph (2) and before the next
    find(article, "s4/a:tail")               its text after the last level inside it
    find(article, "s4/a:heading")            its heading, or :num, its number
    find(article, "s4/a:p(2)")               its second text block, an undesignated paragraph
    find(article, "s4/a:sentence(2)")        a sentence of its own text; `last` is allowed
    find(article, "s4/a:proviso(1)")         a proviso
    find(article, "s4:term(covered-entity)") the level that defines a term
    find(article, "tI:under(salaries-and-expenses)")  matter under a heading
    find(article, "s1:toc(s101)")            an entry in a table of contents
    find(article, "s1/b:table(1):row(2)")    a table, or a row of its body
    find(article, "s1:note")                 the notes under a section of the Code
    find(article, "s1:note(effective-date)") the note with that heading

Steps combine: `s4/a:lead:sentence(2)`. A path that begins `/us/` has the
document's identifier taken off first.
"""

from __future__ import annotations

import re

from .ids import LEVELS, designator, segment, slug
from .names import H, U, is_heading, is_note_mark, law

STEP = re.compile(r":([a-z]+)(?:\(([^()]*)\))?")
ABBREVIATION = re.compile(r"(?:\b(?:U\.S\.C|U\.S|Pub|L|Stat|No|Nos|Sec|Secs|sec|secs|ch|Dr|Mr|Mrs|Ms|St|Inc|Co|Corp|Jr|"
                          r"et seq|Jan|Feb|Mar|Apr|Aug|Sept|Oct|Nov|Dec|cl|par|art|v|[A-Z])\.)$")


def is_level(el) -> bool:
    return law(el) in LEVELS


def text(el) -> str:
    """The words of the law in an element: marginal notes, footnotes and page marks left out."""
    if is_note_mark(el) or law(el) in ("sidenote", "footnote", "note", "notes", "page", "source-credit") or \
            law(el) == "toc" and el.get("origin") in ("editorial", "generated"):
        return ""
    return (el.text or "") + "".join(
        (text(c) if isinstance(c.tag, str) else "") + (" " if c.tag in (H + "p", H + "li") or law(c) in LEVELS or law(c) == "num" else "") + (c.tail or "")
        for c in el)


def level(article, path: str):
    hits = [e for e in article.iter() if e.get("id") == path and is_level(e)]
    if hits:
        return hits[0]
    # A citation may name the title or division of a section whose id leaves it out.
    m = re.search(r"(?:^|/)(s[0-9][^/]*(?:/.*)?)$", path)
    return level(article, m[1]) if m and m[1] != path else None


def own(sec) -> list:
    """The level's text blocks and the levels among them, in order."""
    return [c for c in sec if is_level(c) or c.tag in (H + "p", H + "blockquote", H + "table", H + "ul", U + "new")]


def sentences(s: str) -> list[str]:
    out, start = [], 0
    for m in re.finditer(r"[.?!][”’\")]*(?=\s+[“‘(\[]*[A-Z0-9])", s):
        if ABBREVIATION.search(s[start: m.start() + 1]):
            continue
        out.append(s[start: m.end()].strip())
        start = m.end()
    if s[start:].strip():
        out.append(s[start:].strip())
    return out


def notes(sec) -> list:
    """The notes under a level, without those of the levels in it or set in another note."""
    out = []
    for c in sec:
        if law(c) == "note":
            out.append(c)
        elif law(c) == "notes":
            out.extend(notes(c))
    return out


def note_heading(note) -> str:
    return next(("".join(c.itertext()) for c in note if is_heading(c)), "")


def find(article, path: str) -> str | None:
    doc = article.get("path")
    if path.startswith(doc):
        path = path[len(doc):]
    path = path.lstrip("/#")
    base = STEP.split(path)[0]
    steps = STEP.findall(path[len(base):])
    # Headings of appropriations are part of the id.
    whole = next((e for e in article.iter() if e.get("id") == path and is_level(e)), None)
    if whole is not None:
        return text(whole)
    while steps and steps[0][0] == "under":
        base += f":under({steps.pop(0)[1]})"
    sec = level(article, base) if base else article
    if sec is None:
        return None
    scope: list = own(sec)
    here: str | None = None
    for name, arg in steps:
        if name in ("lead", "after", "tail"):
            at = [i for i, c in enumerate(scope) if is_level(c)]
            if not at:
                return None
            if name == "lead":
                scope = scope[: at[0]]
            else:
                k = at[-1] if name == "tail" else next(
                    (i for i in at if (scope[i].get("id") or "").rsplit("/", 1)[-1] == arg), None)
                if k is None:
                    return None
                end = next((i for i in at if i > k), len(scope))
                scope = scope[k + 1: end]
            here = " ".join(text(c) for c in scope)
        elif name == "heading":
            h = next((c for c in sec if is_heading(c)), None)
            here = text(h)[len(text(h[0])) if len(h) and law(h[0]) == "num" else 0:] if h is not None else None
        elif name == "num":
            here = next((text(c) for c in sec.iter(U + "num")), None)
        elif name == "p":
            ps = [c for c in scope if c.tag == H + "p" and "data-cont" not in c.attrib]
            here = text(ps[int(arg) - 1]) if int(arg) <= len(ps) else None
        elif name == "proviso":
            ps = [e for c in scope if not is_level(c) for e in c.iter(U + "proviso")]
            here = text(ps[int(arg) - 1]) if int(arg) <= len(ps) else None
        elif name == "sentence":
            s = here if here is not None else " ".join(
                text(c) for c in (scope if not any(is_level(c) for c in scope) else scope[: next(
                    i for i, c in enumerate(scope) if is_level(c))]))
            found = sentences(re.sub(r"\s+", " ", s))
            i = -1 if arg == "last" else int(arg) - 1
            here = found[i] if found and i < len(found) else None
        elif name == "term":
            for d in sec.iter(H + "dfn"):
                if slug(text(d)) == arg:
                    up = d.getparent()
                    while not is_level(up) and up is not sec:
                        up = up.getparent()
                    return text(up)
            # A term the file does not mark: the level whose text begins `the term “X”`.
            for lv in [sec, *(e for e in sec.iter() if is_level(e))]:
                words = " ".join(text(c) for c in own(lv) if c.tag == H + "p")
                if any(slug(q) == arg for q in re.findall(r"\bterms? “([^”]+?),?”", words)):
                    return text(lv)
            return None
        elif name == "table":
            tables = [t for c in scope if not is_level(c) for t in ([c] if c.tag == H + "table" else c.iter(H + "table"))]
            if int(arg) > len(tables):
                return None
            scope = [tables[int(arg) - 1]]
            here = text(scope[0])
        elif name == "row":
            rows = [r for c in scope for b in c.iter(H + "tbody") for r in b]
            here = " ".join(text(c) for c in rows[int(arg) - 1]) if int(arg) <= len(rows) else None
        elif name == "note":
            under = notes(sec)
            if arg:
                under = [n for n in under if slug(note_heading(n)) == arg][:1]
            here = " ".join("".join(n.itertext()) for n in under) if under else None
        elif name == "toc":
            here = next((text(li) for li in sec.iter(H + "li") for n in li.iterchildren(H + "a", H + "span")
                         if len(n) and law(n[0]) == "num" and
                         segment(li.get("data-kind") or "", designator(text(n[0]))).lower() == arg.lower()), None)
        else:
            raise ValueError(f"no part is called {name}")
        if here is None:
            return None
    return here if steps else text(sec)


def read(article, path: str) -> list[str] | None:
    """A provision with the words it is read with: the lead-in of each level above it, itself, and the text after each list.

    Position gives all of it. The section is the outermost level read.
    """
    base = STEP.split(path[len(article.get("path")):] if path.startswith(article.get("path")) else path)[0].lstrip("/#")
    sec = level(article, base)
    if sec is None:
        return None
    before, after = [], []
    child = sec
    while law(child) != "section" and is_level(child.getparent()):
        up = child.getparent()
        blocks = own(up)
        at = [i for i, c in enumerate(blocks) if is_level(c)]
        num = next((text(c) for c in up.iterchildren(U + "num")), None) or \
            next((text(h[0]) for h in up if is_heading(h) and len(h) and law(h[0]) == "num"), "")
        lead = " ".join(text(c) for c in blocks[: at[0]]).strip()
        before.insert(0, f"{num} {lead}" if lead else "")
        after.append(" ".join(text(c) for c in blocks[at[-1] + 1:]).strip())
        child = up
    return [s for s in (re.sub(r"\s+", " ", x).strip() for x in (*before, text(sec), *after)) if s]
