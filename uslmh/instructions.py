"""Turns the amending verbs USLM marks into operations with a target and operands.

USLM marks `<amendingAction type="delete">striking</amendingAction>` and the
quoted text beside it, and leaves out which text the verb governs and which
provision it acts on. `annotate(article)` groups them:

    <uslm-op type="replace" target="/us/usc/t42/s1395x/s/2" count="all">striking “<uslm-old><q>X</q></uslm-old>”
      each place it appears and inserting “<uslm-new><q>Y</q></uslm-new>”</uslm-op>

The target is the last provision the lead-ins above the instruction cite, with
the designators they add. An operation whose target cannot be read that way
has no `target`.
"""

from __future__ import annotations

import re

from .ids import LEVELS, SMALL, designator
from .names import H, U, law, uslm

#: What an operand is, held on the `q`, `a` or words until every operation is read, then written as an element around it.
ROLE = "role-in-operation"
VERBS = {"delete": "strike", "insert": "insert", "add": "insert", "substitute": "insert",
         "redesignate": "redesignate", "repeal": "repeal", "amend": "amend"}
LAW = re.compile(r"^/us/(?:usc/t[^/]+/s[^/]+|pl/\d+/\d+/(?:.*/)?s[^/]+|act/[^/]+/[^/]+/(?:.*/)?s[^/]+)(?:/.*)?$")
PIN = re.compile(r"\b(?P<kind>" + "|".join(sorted(SMALL, key=len, reverse=True)) +
                 r")s? (?P<nums>(?:\([0-9A-Za-z-]{1,7}\))+)(?P<more>(?:,|,? and|,? or| through) (?:\w+ )?\()?", re.I)
ORDINAL = {"first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5", "last": "last"}
COUNT = re.compile(r"(?:each|every) place|both places|wherever|the (first|second|third|fourth|fifth|last) place", re.I)
SENTENCE = re.compile(r"\b(first|second|third|fourth|fifth|last) sentence\b", re.I)
LAW_ALONE = re.compile(r"^/us/pl/\d+/\d+$")
OF_ACT = re.compile(r"(?P<before>.*)\bsection (?P<num>\d[\w–-]*)(?P<pins>(?:\([0-9A-Za-z-]{1,7}\))*) of [^.;]*$", re.I | re.S)
INNER = re.compile(r"\b(?:" + "|".join(sorted(SMALL, key=len, reverse=True)) +
                   r") (?P<nums>(?:\([0-9A-Za-z-]{1,7}\))+) of $", re.I)
RANK = {k: i for i, k in enumerate(SMALL)}


class Target:
    """The provision named so far: a base path and the kinds of its last steps."""

    def __init__(self, base: str | None = None, steps: tuple = (), part: str = "", many: bool = False) -> None:
        self.base, self.steps, self.part, self.many = base, steps, part, many

    def cite(self, href: str) -> "Target":
        m = re.match(r"(.*?/s[^/]+)((?:/[^/]+)*)$", href)
        return Target(m[1], tuple((None, d) for d in m[2].split("/") if d)) if m else Target(None)

    def pins(self, text: str) -> "Target":
        """`in paragraph (2)(A)`, `of subsection (b)`, `the matter preceding paragraph (1)`."""
        t = self
        found = []
        for m in PIN.finditer(text):
            before = text[max(0, m.start() - 40): m.start()].lower()
            if re.search(r"(?:as added|as amended|as redesignated|made|added|amended) by $|by (?:striking|redesignating) $|as $", before):
                continue
            part = ""
            if re.search(r"(?:matter|text|language) (?:immediately )?preceding $", before):
                part = "before"
            elif re.search(r"(?:matter|text|language) (?:immediately )?following $", before):
                part = "after"
            kind = m["kind"].lower()
            found.append((kind, re.findall(r"\(([^)]+)\)", m["nums"]), part, bool(m["more"])))
        if len(found) > 1 and re.search(r"\) of (?:such )?(?:sub|para|cla)", text):
            found.sort(key=lambda f: RANK[f[0]])
        for kind, nums, part, more in found:
            steps = tuple(s for s in t.steps if s[0] is None or RANK[s[0]] < RANK[kind])
            if steps and steps[-1][0] is None and any(s[0] is None for s in t.steps):
                # The section reference carried designators of its own; trust its depth.
                steps = steps[: RANK[kind] if len(steps) > RANK[kind] else len(steps)]
            if part == "before":
                t = Target(t.base, steps, ":lead", more)
            elif part == "after":
                t = Target(t.base, steps, f":after({nums[-1]})", more)
            else:
                levels = SMALL[RANK[kind]: RANK[kind] + len(nums)]
                t = Target(t.base, (*steps, *zip(levels, nums)), "", more)
        m = SENTENCE.search(text)
        if m and t is not None:
            t = Target(t.base, t.steps, t.part.split(":sentence")[0] + f":sentence({ORDINAL[m[1].lower()]})", t.many)
        elif re.search(r"\bin the (?:\w+ )?heading\b", text):
            t = Target(t.base, t.steps, ":heading", t.many)
        return t

    def path(self) -> str | None:
        if not self.base or self.many:
            return None
        return "/".join([self.base, *(d for _, d in self.steps)]) + self.part


def of_act(said: str, act: str) -> Target | None:
    """`Section 4007(b) of the Supplemental Appropriations Act, 2008 (Public Law 110–252`."""
    m = OF_ACT.match(said)
    if not m or re.search(r"\b(?:added|amended|redesignated|made|enacted) by\s+$", m["before"]):
        return None
    steps = re.findall(r"\(([^)]+)\)", m["pins"])
    before = m["before"]
    outer: list = []  # `Subparagraph (A) of subsection (a)(3) of section 3001`, read from the right
    while inner := INNER.search(before):
        outer += re.findall(r"\(([^)]+)\)", inner["nums"])
        before = before[: inner.start()]
    return Target().cite("/".join([f"{act}/s{designator(m['num'])}", *steps, *outer]))


def annotate(article) -> dict:
    counts = {"operations": 0, "with a target": 0, "with text to strike or insert": 0}

    def visit(sec, target: Target) -> None:
        here = target
        for el in list(sec):
            if el.tag == H + "p":
                here = paragraph(el, here, counts)
            elif law(el) in LEVELS:
                visit(el, here)
    for sec in list(article.iter(U + "section")):
        if not any(a.tag == H + "blockquote" or law(a) in APART for a in sec.iterancestors()):
            visit(sec, Target())
    operands(article)
    return counts


APART = {"sidenote", "footnote", "note", "notes"}


def operands(article) -> None:
    """Write `<uslm-old>`, `<uslm-new>`, `<uslm-at>` and `<uslm-through>` around what each operation acts on."""
    for el in [e for e in article.iter() if isinstance(e.tag, str) and e.get(ROLE)]:
        role = el.attrib.pop(ROLE)
        if el.tag == H + "span":
            el.tag = U + role
            continue
        box = uslm(role)
        el.addprevious(box)
        box.tail, el.tail = el.tail, None
        box.append(el)


def pieces(p):
    """The paragraph as a list of text strings and child elements."""
    out = [p.text or ""]
    for c in p:
        out += [c, c.tail or ""]
    return out


def paragraph(p, target: Target, counts: dict) -> Target:
    verbs = [c for c in p if law(c) == "verb"]
    # What the paragraph cites before its first verb, or all of it, narrows the target.
    seq = pieces(p)
    segments: list = []  # (verb element or None, following pieces)
    current: tuple = (None, [])
    for x in seq:
        if not isinstance(x, str) and law(x) == "verb":
            segments.append(current)
            current = (x, [])
        else:
            current[1].append(x)
    segments.append(current)

    def narrow(t: Target, xs: list) -> Target:
        text = said = ""
        for x in xs:
            said += x if isinstance(x, str) else "".join(x.itertext())
            href = "" if isinstance(x, str) else x.get("href") or ""
            if isinstance(x, str):
                text += x
            elif x.tag == H + "a" and LAW_ALONE.match(href) and (own := of_act(said, href)):
                t, text = own, ""
            elif x.tag == H + "a" and (x.get("data-extent") or href.endswith(":note")):
                # `42 U.S.C. 241 et seq.` and `26 U.S.C. 3304 note` place an Act in the Code;
                # the section amended is the Act's.
                if not (t.base or "").startswith("/us/pl/"):
                    t = Target()
                text = ""
            elif x.tag == H + "a" and x.get("href") and LAW.match(x.get("href")):
                t = t.pins(text) if t.base else t
                if not re.search(r"as (?:\w+ )?(?:added|amended|redesignated)[^)]*$", text):
                    t = t.cite(x.get("href"))
                text = ""
            elif x.tag != H + "q":
                text += "".join(x.itertext())
        return t.pins(text) if t.base else t

    target = narrow(target, segments[0][1])
    if not verbs:
        return target
    lead = target
    ops: list = []
    for verb, rest in segments[1:]:
        op = VERBS.get(verb.get("type") or "", "amend")
        if op == "amend":
            text = "".join(x if isinstance(x, str) else "" for x in rest)
            restates = "to read as follows" in text
            lead = target = narrow(target, [text])
            if not restates:
                unwrap(verb)
                continue
            ops.append([verb, "restate", rest])
            continue
        prev = ops[-1] if ops else None
        gap = "".join(x if isinstance(x, str) else "" for x in prev[2]) if prev else ""
        if op == "insert" and prev and prev[1] == "strike" and re.search(r"\band\s*$", gap) and ";" not in gap:
            prev[1] = "replace"
            prev[2] += [verb, *rest]
            prev.append(verb)
            continue
        ops.append([verb, op, rest])
    for op in ops:
        group(p, op, narrow_before(lead, p, op[0]), counts)
    return lead


def narrow_before(t: Target, p, verb) -> Target:
    """`, in paragraph (2), by striking`: designators between the last operation and this verb."""
    prev = verb.getprevious()
    text = (prev.tail if prev is not None else p.text) or ""
    if prev is not None and law(prev) == "op":
        text = re.sub(r"^.*?[;,]", "", text)
        return t.pins(text) if t.base and re.search(r"\bin\b", text) else t
    return t


def group(p, op, target: Target, counts: dict) -> None:
    verb, kind, rest = op[0], op[1], op[2]
    box = uslm("op", type=kind)
    index = p.index(verb)
    # The operation runs to its last operand, and on through a phrase that places it.
    last = verb
    for x in rest:
        if not isinstance(x, str) and (x.tag in (H + "q", H + "a") or x is op[-1]):
            last = x
    members = [verb]
    n = verb.getnext()
    while last is not verb and n is not None:
        members.append(n)
        if n is last:
            break
        n = n.getnext()
    tail = members[-1].tail or ""
    stop = re.search(r"[;.]|, (?:by|in)\b|, and (?!\()| and by\b|$", tail)
    keep, after = tail[: stop.start()], tail[stop.start():]
    if not re.search(r"\w", keep):
        m = re.match(r"[”’\"]*", tail)
        keep, after = tail[: m.end()], tail[m.end():]
    p.insert(index, box)
    prev = verb
    box.text = verb.text
    quotes = []
    for m in members[1:]:
        extra = prev.tail or ""
        if law(m) == "verb":
            extra += m.text or ""
        if len(box):
            box[-1].tail = (box[-1].tail or "") + extra if prev is verb or law(prev) == "verb" else extra
        else:
            box.text = (box.text or "") + extra
        if law(m) != "verb":
            box.append(m)
            if m.tag == H + "q":
                quotes.append(m)
        prev = m
    if len(box):
        box[-1].tail = ((box[-1].tail or "") if law(prev) == "verb" else "") + keep
    else:
        box.text = (box.text or "") + keep
    if verb.getparent() is p:
        p.remove(verb)
    box.tail = after
    for v in op[3:]:
        if v.getparent() is p:
            p.remove(v)

    text = "".join(box.itertext())
    block = p.getnext()
    while block is not None and law(block) in APART:
        block = block.getnext()
    has_block = block is not None and block.tag == H + "blockquote" and not re.search(r"\w", box.tail or "")
    label(kind, box, quotes, text)
    if has_block and kind in ("insert", "replace", "restate"):
        block.set(ROLE, "new")
    m = COUNT.search(text)
    if m:
        box.set("count", ORDINAL.get((m[1] or "").lower(), "all"))
    if kind == "insert" and "pos" not in box.attrib:
        if re.search(r"\bbefore the (?:final |last )?(?:period|semicolon|comma|colon|dash)\b", text):
            box.set("pos", "before-end")
        elif re.search(r"\bat the end\b(?! of)", text):
            box.set("pos", "end")
        elif re.search(r"\bat the beginning\b", text):
            box.set("pos", "start")
    if kind in ("strike", "replace") and "all that follows" in text and len([q for q in quotes if q.get(ROLE) == "through"]) == 0:
        box.set("extent", "to-end")
    target = provisions(kind, box, target, bool(quotes) and quotes[0].get(ROLE) == "old")
    described(kind, box, has_block)
    path = target.path()
    counts["operations"] += 1
    if path:
        box.set("target", path)
        counts["with a target"] += 1
    counts["with text to strike or insert"] += bool(quotes) or has_block


NAMED = re.compile(r"(?P<kind>" + "|".join(sorted(SMALL, key=len, reverse=True)) + r")s? "
                   r"\([0-9A-Za-z-]{1,7}\)(?:(?:, and |, | and | through )\([0-9A-Za-z-]{1,7}\))*(?!\()")


def provisions(kind: str, box, target: Target, quoted: bool) -> Target:
    """Operands that are provisions: struck, redesignated, or the place of an insertion."""
    text = box.text or ""
    if not target.base:
        return target
    if kind == "redesignate":
        m = re.match(rf"(\w+ ){NAMED.pattern}", text)
        n = re.search(rf"(?<= as ){NAMED.pattern}", text)
        if m and n:
            link(box, [(m.end(1), m.end(), "old"), (n.start(), n.end(), "new")], target)
        return target
    if kind == "insert":
        m = re.match(rf"\w+ (?:immediately )?(?P<pos>after|before) (?=(?P<what>{NAMED.pattern}))", text)
        if m:
            box.set("pos", m["pos"])
            link(box, [(m.end(), m.end() + len(m["what"]), "at")], target)
        return target
    if quoted:
        return target
    m = re.match(rf"(?:striking|amending|deleting)(?: out)? (?=(?P<what>{NAMED.pattern}))", text)
    if m:
        end = m.end() + len(m["what"])
        link(box, [(m.end(), end, "old")], target)
        if len(re.findall(r"\(", m["what"])) == 1:
            return target.pins(m["what"])
    return target


def link(box, spans: list, target: Target) -> None:
    """Wrap each provision named in the spans of `box.text` in a link to it."""
    text, box.text = box.text, None
    at, last = 0, None

    def put(s: str) -> None:
        if last is None:
            box.text = (box.text or "") + s
        else:
            last.tail = (last.tail or "") + s

    place = 0
    for start, end, role in spans:
        put(text[at:start])
        phrase = text[start:end]
        rank = RANK[NAMED.match(phrase)["kind"]]
        level = SMALL[rank]
        nums = list(re.finditer(r"\(([^)]+)\)", phrase))
        begin = 0
        i = 0
        while i < len(nums):
            a = box.makeelement(H + "a", {ROLE: role})
            one = Target(target.base, tuple(s for s in target.steps if s[0] is None or RANK[s[0]] < rank))
            href = lambda d: "/".join([one.base, *(x for _, x in one.steps), d])  # noqa: E731
            a.set("href", href(nums[i][1]))
            stop = nums[i].end()
            if i + 1 < len(nums) and phrase[nums[i].end(): nums[i + 1].start()] == " through ":
                i += 1
                a.set("data-through", href(nums[i][1]))
                stop = nums[i].end()
            lead = begin if begin == 0 else nums[i - (1 if a.get("data-through") else 0)].start()
            if begin:
                put(phrase[begin:lead])
            a.text = phrase[lead:stop]
            box.insert(place, a)
            place += 1
            last = a
            begin = stop
            i += 1
        at = end
    put(text[at:])


MARKS = {"period": ".", "semicolon": ";", "comma": ",", "colon": ":", "dash": "—"}
OLD = re.compile(r"(?:striking|deleting|redesignating)(?: out)? (?P<what>\S.*?)(?= and (?:inserting|substituting|adding)\b| as |$)", re.I | re.S)
NEW = re.compile(r"(?:(?:inserting|adding|substituting)(?: in lieu thereof| in its place)?|(?:^| )as) (?P<what>\S.*?)(?= after | before | at the end|, respectively|$)", re.I | re.S)


def described(kind: str, box, has_block: bool) -> None:
    """Operands the instruction names and does not quote: `the period at the end`, `a semicolon`."""
    have = {x.get(ROLE) for x in box.iter(H + "q", H + "a")}
    want = []
    if kind in ("strike", "replace", "redesignate") and "old" not in have:
        want.append(("old", OLD))
    if (kind in ("insert", "replace") and "new" not in have and not has_block) or \
            (kind == "redesignate" and "new" not in have):
        want.append(("new", NEW))
    for role, rx in want:
        for node in [box, *box]:
            s = (node.text if node is box else node.tail) or ""
            m = rx.search(s)
            if not m:
                continue
            what = m["what"].rstrip(" ,")
            if not re.search(r"\w", what) or re.fullmatch(r"(?:the )?following.*", what, re.I | re.S):
                continue
            span = box.makeelement(H + "span", {ROLE: role})
            span.text = what
            mark = re.match(r"(?:the|a)(?: \w+)? (period|semicolon|comma|colon|dash)\b", what)
            if mark:
                span.set("text", MARKS[mark[1]])
            start = m.start("what")
            span.tail = s[start + len(what):]
            if node is box:
                box.text = s[:start]
                box.insert(0, span)
            else:
                node.tail = s[:start]
                box.insert(box.index(node) + 1, span)
            break


def label(kind: str, box, quotes: list, text: str) -> None:
    """Which quotation is struck, inserted, or names the place."""
    for i, q in enumerate(quotes):
        prev = q.getprevious()
        lead = (prev.tail if prev is not None else box.text) or ""
        word = re.search(r"\b(after|before|following|preceding|through|inserting|insert|adding|striking|strike)\b(?!.*\b(?:after|before|"
                         r"following|preceding|through|inserting|insert|adding|striking|strike)\b)", lead, re.I | re.S)
        w = word[1].lower() if word else ""
        if w in ("after", "following", "before", "preceding") and kind in ("insert", "strike", "replace") \
                and "the following" not in lead:
            q.set(ROLE, "at")
            box.set("pos", "after" if w in ("after", "following") else "before")
        elif w == "through":
            q.set(ROLE, "through")
        elif w.startswith("strik"):
            q.set(ROLE, "old")
        elif w.startswith("insert") or w == "adding":
            q.set(ROLE, "new")
        else:
            q.set(ROLE, quotes[i - 1].get(ROLE) if i else {"strike": "old", "replace": "old"}.get(kind, "new"))


def unwrap(el) -> None:
    """Remove a tag and keep its text."""
    parent, prev = el.getparent(), el.getprevious()
    s = "".join(el.itertext()) + (el.tail or "")
    if prev is not None:
        prev.tail = (prev.tail or "") + s
    else:
        parent.text = (parent.text or "") + s
    el.tail = None
    parent.remove(el)
