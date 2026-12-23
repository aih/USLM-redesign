"""USLM 1 or 2 to the XHTML form.

`convert(element, doc)` takes a law, resolution or Code title, or one level of
one, and returns an `<article>`. `document(article, title)` wraps it in a page.
"""

from __future__ import annotations

import re

from lxml import etree

from .ids import BIG, SMALL, Paths, clean, designator, segment, slug

XH = "http://www.w3.org/1999/xhtml"
H = f"{{{XH}}}"

KIND = {k: k for k in (*BIG, "section", *SMALL, "level")} | {
    "appropriations": "appropriation", "courtRule": "rule", "reorganizationPlan": "plan",
    "reorganizationPlans": "level", "courtRules": "level", "compiledAct": "level",
}
TEXT = {"chapeau", "content", "continuation", "text"}
NOTES = {"note", "statutoryNote", "editorialNote", "changeNote", "sourceCredit", "effectiveDateNote", "uscNote",
         "authority", "organizationNote", "explanationNote", "citationNote", "legislativeHistory"}
#: USLM inline element → (HTML element, value of data-law or None)
INLINE = {
    "i": ("i", None), "b": ("b", None), "sup": ("sup", None), "sub": ("sub", None),
    "term": ("dfn", None), "proviso": ("span", "proviso"), "shortTitle": ("cite", "short-title"),
    "quotedText": ("q", None),
}
#: Elements whose content is kept and whose tag is dropped.
UNWRAP = {"inline", "span", "headingText", "fillIn", "elided", "committee", "p2", "center", "text", "content",
          "chapeau", "listContent", "docTitle", "name", "role", "signatureDate", "actionDescription", "notation", "autograph",
          "entity", "organization", "affiliation", "enactingFormula", "resolvingClause", "statement"}
DOC_KIND = {"pLaw": "act", "uscDoc": "code", "resolution": "resolution", "bill": "bill",
            "presidentialDoc": "presidential-document", "statuteCompilation": "compilation"}


def name(el) -> str:
    return etree.QName(el).localname


def kids(el):
    return [c for c in el if isinstance(c.tag, str)]


def tidy(s: str | None) -> str:
    return re.sub(r"[ \t\r\n]+", " ", (s or "").replace("\u00ad", ""))


def html(tag: str, law: str | None = None, **attrs):
    el = etree.Element(H + tag, nsmap={None: XH})
    if law:
        el.set("data-law", law)
    for k, v in attrs.items():
        if v is not None:
            el.set(k.replace("_", "-"), v)
    return el


def add_text(el, s: str) -> None:
    if not s:
        return
    last = el[-1] if len(el) else None
    if last is None:
        el.text = (el.text or "") + s
    else:
        last.tail = (last.tail or "") + s


class Flow:
    """Mixed content laid out as `p` elements and the blocks between them.

    A block inside a sentence ends the `p`; the rest of the sentence goes in a
    `p` with `data-cont`. Inline elements open at that point are opened again.
    """

    def __init__(self, conv: "Converter") -> None:
        self.conv, self.out = conv, []
        self.p, self.open, self.cont = None, [], False
        self.asides: list = []

    def deepest(self):
        node = self.p
        for _ in self.open:
            node = node[-1]
        return node

    def begin(self) -> None:
        if self.p is None:
            self.p = html("p", data_cont="" if self.cont else None)
            node = self.p
            for tag, law, attrs in self.open:
                child = html(tag, law, **attrs)
                node.append(child)
                node = child

    def text(self, s: str | None) -> None:
        s = tidy(s)
        if not s or (self.p is None and not s.strip()):
            return
        self.begin()
        add_text(self.deepest(), s)

    def inline(self, el, tag: str, law: str | None, **attrs) -> None:
        self.begin()
        self.deepest().append(html(tag, law, **attrs))
        self.open.append((tag, law, attrs))
        self.walk(el)
        if self.p is not None:
            node = self.deepest()
            if not node.text and not len(node) and tag != "span":
                node.getparent().remove(node)
        self.open.pop()

    def leaf(self, el) -> None:
        self.begin()
        self.deepest().append(el)

    def end(self, cont: bool = False) -> None:
        if self.p is not None:
            prune(self.p)
            if "".join(self.p.itertext()).strip() or len(self.p):
                self.out.append(self.p)
            self.p = None
        self.out += self.asides
        self.asides = []
        self.cont = cont

    def block(self, el) -> None:
        self.end(cont=self.p is not None or self.cont)
        self.cont = True
        if el is not None:
            self.out.append(el)

    def walk(self, el) -> None:
        self.text(el.text)
        for c in el:
            if isinstance(c.tag, str):
                self.child(c)
            self.text(c.tail)

    def child(self, c) -> None:
        n, conv = name(c), self.conv
        if n in KIND:
            self.block(conv.level(c))
        elif n == "p":
            self.end()
            self.walk(c)
            self.end()
        elif n in ("quotedContent", "amendmentContent"):
            origin = c.get("origin") or None
            if holds_blocks(c):
                q = html("blockquote", cite=origin)
                conv.quoted += 1
                q.extend(conv.flow(c))
                conv.quoted -= 1
                self.block(q)
            else:
                self.inline(c, "q", None, cite=origin)
        elif n == "ref":
            if "footnoteRef" in (c.get("class") or ""):
                self.leaf(conv.marker(c))
            elif c.get("href"):
                self.inline(c, "a", None, href=conv.href(c.get("href")) + conv.of_note(c),
                            **conv.et_seq(c.get("href")))
            else:
                self.walk(c)
        elif n == "a" and c.get("href"):
            self.inline(c, "a", None, href=conv.href(c.get("href")))
        elif n in ("date", "approvedDate"):
            if re.fullmatch(r"\d{4}-\d\d-\d\d", c.get("date") or ""):
                self.inline(c, "time", None, datetime=c.get("date"))
            else:
                self.walk(c)
        elif n == "amendingAction":
            self.inline(c, "span", "verb", data_op=c.get("type"))
        elif n in INLINE:
            tag, law = INLINE[n]
            self.inline(c, tag, law)
        elif n == "inline" and "smallCaps" in (c.get("class") or "").split() and self.open_heading is False:
            self.inline(c, "span", "sc")
        elif n == "page":
            self.leaf(conv.page(c))
        elif n == "br":
            self.leaf(html("br"))
        elif n in ("sidenote", "footnote", "endnote") or (n == "note" and c.get("type") == "footnote"):
            self.asides.append(conv.aside(c, "sidenote" if n == "sidenote" else "footnote"))
        elif n in ("toc", "index"):
            self.block(conv.toc(c))
        elif n == "referenceItem":
            self.block(conv.toc(c.getparent()) if c.getprevious() is None else None)
        elif n == "table":
            self.block(conv.table(c))
        elif n == "layout":
            self.block(conv.layout(c))
        elif n == "list":
            self.block(conv.list(c))
        elif n in ("figure", "img"):
            self.block(conv.figure(c))
        elif n in ("crossHeading", "heading", "subheading", "caption"):
            f = conv.flow(c, heading=True)
            for x in f:
                if x.tag == H + "p":
                    x.set("data-law", "cross-heading")
            self.block(None)
            self.out += f
        elif n in NOTES or n == "notes":
            self.block(conv.note(c))
        elif n == "math":
            self.leaf(conv.verbatim(c))
        elif n == "num" and name(c.getparent()) in ("footnote", "note"):
            pass
        elif n == "num":
            self.inline(c, "span", "num")
        elif n in UNWRAP:
            self.walk(c)
        else:
            conv.unknown[n] = conv.unknown.get(n, 0) + 1
            self.walk(c)

    open_heading = False


def without_pages(el) -> str:
    return (el.text or "") + "".join(
        ("" if not isinstance(c.tag, str) or name(c) == "page" else without_pages(c)) + (c.tail or "") for c in el)


def kids_deep(el):
    return [d for d in el.iterdescendants() if isinstance(d.tag, str)]


def holds_blocks(el) -> bool:
    """A quotation of provisions, paragraphs or tables, and not of words in a sentence."""
    return any(name(d) in KIND or name(d) in ("p", "toc", "table", "list", "crossHeading", "layout", "notes")
               for d in kids_deep(el))


def prune(el) -> None:
    """Drop wrappers left empty where a block split them, and spaces at the ends."""
    for d in list(el.iter()):
        if d is not el and d.tag not in (H + "br", H + "img") and not d.get("data-page") \
                and not len(d) and not (d.text or "").strip() and d.getparent() is not None:
            parent, tail, text = d.getparent(), d.tail or "", d.text or ""
            prev = d.getprevious()
            if prev is not None:
                prev.tail = (prev.tail or "") + text + tail
            else:
                parent.text = (parent.text or "") + text + tail
            d.tail = None
            parent.remove(d)
    first = el
    while not (first.text or "").strip() and len(first) and not first[0].get("data-page"):
        first.text = None
        first = first[0]
    if first.text:
        first.text = first.text.lstrip(" \u2003\u2002")
    if len(el) and el[-1].tail:
        el[-1].tail = el[-1].tail.rstrip()
    elif not len(el) and el.text:
        el.text = el.text.rstrip()


class Converter:
    def __init__(self, doc: str, rank: int = 1) -> None:
        self.doc, self.paths, self.unknown = doc.rstrip("/"), Paths(), {}
        self.notes = 0
        self.quoted = 0
        self.restarts = False
        self.path: list[str] = []
        self.big: list[str] = []
        self.rank = [rank]

    # ---- references

    def href(self, h: str) -> str:
        """USLM paths are kept, with a hyphen for a dash and `et seq.` taken out."""
        h = re.sub(r"[\u2010-\u2015]", "-", h.strip()).replace(" ", "%20")
        h = re.sub(r"/etseq$", "", h)
        if h == self.doc:
            return h
        return "#" + h[len(self.doc) + 1:] if h.startswith(self.doc + "/") else h

    @staticmethod
    def et_seq(h: str) -> dict:
        return {"data_extent": "et-seq"} if h.endswith("/etseq") else {}

    @staticmethod
    def of_note(ref) -> str:
        """`26 U.S.C. 3304 note` is the note under section 3304; USLM's href is the section's."""
        h = ref.get("href")
        cites = re.search(r"\bnotes?\b", "".join(ref.itertext())) or re.match(r",? notes?\b", ref.tail or "")
        return ":note" if cites and re.match(r"/us/usc/t[^/]+/s[^/]+$", h.strip()) else ""

    def marker(self, el):
        a = html("a", "footnote-ref", href="#" + el.get("idref", ""), role="doc-noteref")
        a.text = "".join(el.itertext()).strip()
        return a

    def page(self, el):
        ident = re.sub(r"[\u2010-\u2015]", "-", el.get("identifier") or "")
        s = html("span", "page", role="doc-pagebreak")
        label = tidy("".join(el.itertext())).strip()
        s.set("data-page", label or "?")
        s.set("aria-label", label or "?")
        if ident.startswith("/us/stat/") and not self.quoted:
            s.set("id", self.paths.take(ident[4:]))
        return s

    # ---- text

    def flow(self, el, heading: bool = False) -> list:
        f = Flow(self)
        f.open_heading = heading
        f.walk(el)
        f.end()
        return f.out

    def aside(self, el, law: str):
        a = html("aside", law, id=(el.get("id") if law == "footnote" else None))
        if law == "footnote":
            a.set("role", "doc-footnote")
        num = next((c for c in kids(el) if name(c) == "num"), None)
        a.extend(self.flow(el))
        if num is not None and len(a):
            s = html("span", "num")
            s.text = tidy("".join(num.itertext())).strip()
            s.tail = " " + (a[0].text or "").lstrip()
            a[0].text = None
            a[0].insert(0, s)
        return a

    # ---- levels

    def level(self, el):
        n = name(el)
        kind = KIND[n]
        sec = html("section", kind)
        if el.get("status"):
            sec.set("data-status", el.get("status"))
        num = next((c for c in kids(el) if name(c) == "num"), None)
        head = next((c for c in kids(el) if name(c) == "heading"), None)
        saved = self.path, self.big
        if not self.quoted:
            self.identify(sec, el, kind, num, head)
        headed = False
        asides: list = []
        h = None
        if head is not None and "".join(head.itertext()).strip():
            h = html(f"h{min(self.rank[-1] + 1, 6)}")
            self.fill(h, head, asides, heading=True)
            headed = True
        if num is not None and "".join(num.itertext()).strip():
            s = html("span", "num")
            self.fill(s, num, asides)
            kidnames = [name(c) for c in kids(el)]
            if h is not None and kidnames.index("num") < kidnames.index("heading"):
                s.tail = " " + (h.text or "")
                h.text = None
                h.insert(0, s)
            else:
                if h is not None:
                    sec.append(h)
                    h = None
                sec.append(s)
        if h is not None:
            sec.append(h)
        sec.extend(asides)
        self.rank.append(self.rank[-1] + (1 if headed else 0))
        footer = None
        for c in kids(el):
            m = name(c)
            if c is num or c is head:
                continue
            if m == "sourceCredit":
                footer = html("footer", "source-credit")
                footer.extend(self.flow(c))
                sec.append(footer)
            elif m in KIND:
                sec.append(self.level(c))
            elif m in TEXT:
                sec.extend(self.flow(c))
            else:
                f = Flow(self)
                f.child(c)
                f.end()
                sec.extend(f.out)
        self.rank.pop()
        self.path, self.big = saved
        return sec

    def fill(self, target, el, asides: list, heading: bool = False) -> None:
        """Inline content only; notes set inside it go to `asides`."""
        for x in self.flow(el, heading):
            if x.tag == H + "p":
                if len(target) or target.text:
                    add_text(target, " ")
                add_text(target, x.text or "")
                for c in list(x):
                    target.append(c)
            else:
                asides.append(x)

    def identify(self, sec, el, kind, num, head) -> None:
        value = None
        if num is not None:
            value = clean(num.get("value") or num.get("startValue") or "") or \
                designator("".join(num.itertext()))
        if value and " " not in value:
            if kind == "section":
                base = self.big if self.restarts else []
            elif kind in SMALL or kind == "level":
                base = self.path
            else:
                base = self.big
            path = "/".join([*base, segment(kind, value)])
        elif kind == "section" and self.first_unnumbered(el):
            path = "/".join([*(self.big if self.restarts else []), "s1"])
        elif kind == "appropriation" and head is not None and slug("".join(head.itertext())):
            path = "/".join(self.path) + f":under({slug(''.join(head.itertext()))})"
        else:
            return
        path = self.paths.take(path)
        sec.set("id", path)
        if num is not None and num.get("endValue"):
            sec.set("data-through", re.sub(r"[^/]+$", segment(kind, clean(num.get("endValue"))), path))
        self.path = [path]
        if kind != "section" and kind not in SMALL and kind != "level":
            self.big = [path]

    def first_unnumbered(self, el) -> bool:
        if "s1" in self.paths.seen or self.numbered_one:
            return False
        return True

    numbered_one = False

    # ---- notes, tables, lists

    def note(self, el):
        n = name(el)
        if n == "notes":
            box = html("aside", "notes")
            for c in kids(el):
                box.append(self.note(c)) if name(c) in NOTES else box.extend(self.flow(c))
            return box
        if n == "sourceCredit":
            f = html("footer", "source-credit")
            f.extend(self.flow(el))
            return f
        inside = el.getparent() is not None and name(el.getparent()) == "notes"
        s = html("section" if inside else "aside", "note")
        topic = el.get("topic") or ("legislativeHistory" if n == "legislativeHistory" else None)
        if topic:
            s.set("data-topic", re.sub(r"(?<=[a-z])([A-Z])", lambda m: "-" + m[1].lower(), topic))
        saved, self.quoted = self.quoted, self.quoted + 1
        head = next((c for c in kids(el) if name(c) == "heading"), None)
        asides: list = []
        if head is not None and "".join(head.itertext()).strip():
            h = html(f"h{min(self.rank[-1] + 1, 6)}")
            self.fill(h, head, asides, heading=True)
            s.append(h)
            s.extend(asides)
        f = Flow(self)
        f.text(el.text)
        for c in el:
            if isinstance(c.tag, str) and c is not head:
                f.child(c)
            f.text(c.tail)
        f.end()
        s.extend(f.out)
        self.quoted = saved
        return s

    def table(self, el):
        t = html("table")
        for c in kids(el):
            n = name(c)
            if n == "caption":
                cap = html("caption")
                self.fill(cap, c, [])
                t.insert(0, cap)
            elif n in ("thead", "tbody", "tfoot"):
                part = html(n)
                for r in kids(c):
                    part.append(self.row(r))
                t.append(part)
            elif n == "tr":
                if not len(t) or t[-1].tag != H + "tbody":
                    t.append(html("tbody"))
                t[-1].append(self.row(c))
        # HTML 4, which USLM's tables follow, sets the foot before the body.
        t.extend([x for x in t if x.tag == H + "tfoot"])
        return t

    def row(self, el):
        r = html("tr")
        for c in kids(el):
            cell = html("th" if name(c) == "th" else "td")
            for a in ("colspan", "rowspan"):
                if (c.get(a) or "1") != "1":
                    cell.set(a, c.get(a))
            self.cell(cell, c)
            r.append(cell)
        return r

    def cell(self, cell, c) -> None:
        out = self.flow(c)
        if len(out) == 1 and out[0].tag == H + "p":
            cell.text = out[0].text
            for x in list(out[0]):
                cell.append(x)
        else:
            cell.extend(out)

    def layout(self, el):
        t = html("table", "columns")
        body = html("tbody")
        t.append(body)
        rows = [c for c in kids(el)]
        if rows and all(name(c) == "column" for c in rows):
            rows = [el]
        for c in rows:
            r = html("tr")
            for col in kids(c):
                cell = html("th" if name(c) == "header" else "td")
                self.cell(cell, col)
                r.append(cell)
            if not len(r):
                cell = html("td")
                self.cell(cell, c)
                r.append(cell)
            body.append(r)
        return t

    def toc(self, el):
        nav = html("nav", "contents")
        ol = html("ol")
        nav.append(ol)
        head = next((c for c in kids(el) if name(c) == "heading"), None)
        if head is not None:
            p = html("p", "cross-heading")
            self.fill(p, head, [])
            nav.insert(0, p)
        for it in el.iter("{*}referenceItem", "{*}tocItem", "{*}groupItem", "{*}headingItem"):
            if any(name(a) in ("referenceItem", "tocItem") for a in it.iterancestors()):
                continue
            cells = [c for c in kids(it) if name(c) in ("designator", "label", "column", "target")] or [it]
            li = html("li", data_level=it.get("role") if name(it) == "groupItem" else None)
            for i, c in enumerate(cells):
                text = tidy(without_pages(c)).strip()
                ref = next(iter(c.iter("{*}ref")), None)
                node = html("a", href=self.href(ref.get("href"))) if ref is not None and ref.get("href") else html("span")
                node.text = text
                if i == 0 and len(cells) > 1:
                    node.set("data-law", "num")
                elif name(c) == "target":
                    node.set("data-law", "page-number")
                elif node.tag == H + "span":
                    add_text(li, (" " if i else "") + text)
                    continue
                if i:
                    add_text(li, " ")
                li.append(node)
            for pg in it.iter("{*}page"):
                li.append(self.page(pg))
            ol.append(li)
        return nav if len(ol) else None

    def list(self, el):
        ul = html("ul")
        for it in kids(el):
            li = html("li")
            self.cell(li, it)
            ul.append(li)
        return ul

    def figure(self, el):
        img = el if name(el) == "img" else next(iter(el.iter("{*}img")), None)
        f = html("figure")
        if img is not None:
            f.append(html("img", src=(img.get("src") or "").rsplit("/", 1)[-1], alt=img.get("alt") or ""))
        return f

    def verbatim(self, el):
        copy = etree.fromstring(etree.tostring(el, with_tail=False))
        etree.cleanup_namespaces(copy)
        return copy


def restarts(el) -> bool:
    """Does the document use a section number twice? Then sections carry their divisions and titles."""
    seen = set()
    for s in sections(el):
        num = next((c for c in kids(s) if name(c) == "num"), None)
        v = clean(num.get("value") or "") if num is not None else None
        if v is None:
            continue
        if v in seen:
            return True
        seen.add(v)
    return False


def sections(el):
    for s in el.iter("{*}section"):
        if not any(name(a) in ("quotedContent", "note", "notes") for a in s.iterancestors()):
            yield s


def convert(el, doc: str) -> tuple:
    """An `<article>` for a document or for one level of it, and what was not recognized."""
    n = name(el)
    conv = Converter(doc)
    conv.restarts = restarts(el)
    conv.numbered_one = any(
        (c.get("value") or "") == "1" for s in sections(el) for c in kids(s) if name(c) == "num")
    art = html("article", DOC_KIND.get(n, "act" if "/usc/" not in doc else "code"), data_doc=conv.doc)
    if n in KIND:
        art.append(conv.level(el))
        localize(art)
        return art, conv.unknown
    main = next((c for c in kids(el) if name(c) == "main"), el)
    header = html("header")
    for lt in main.iter("{*}officialTitle"):
        p = html("p", "long-title")
        conv.fill(p, lt, header)
        header.insert(0, p)
        for c in lt.getparent():
            if name(c) == "sidenote":
                header.append(conv.aside(c, "sidenote"))
        break
    preface = next((c for c in kids(el) if name(c) == "preface"), None)
    if preface is not None:
        p = html("p", "number")
        for c in kids(preface):
            p.append(conv.page(c)) if name(c) == "page" else say(p, re.sub(r"\s+", " ", "".join(c.itertext())).strip() + " ")
        header.insert(0, p)
    for tag, law in (("enactingFormula", "enacting"), ("resolvingClause", "resolving")):
        e = next((c for c in kids(main) if name(c) == tag), None)
        if e is not None:
            p = html("p", law)
            conv.fill(p, e, header)
            header.append(p)
    if len(header):
        art.append(header)
    footer = html("footer")
    for c in kids(main):
        m = name(c)
        if m in KIND:
            if n == "uscDoc" and m == "title":
                # The title is the document; its number and heading are the h1.
                h = html("h1")
                for part in kids(c)[:2]:
                    if name(part) in ("num", "heading"):
                        conv.fill(h, part, [])
                art.insert(0, h)
                for g in kids(c):
                    if name(g) in KIND:
                        art.append(conv.level(g))
                    elif name(g) not in ("num", "heading"):
                        f = Flow(conv)
                        f.child(g)
                        f.end()
                        art.extend(f.out)
            else:
                art.append(conv.level(c))
        elif m in ("longTitle", "enactingFormula", "resolvingClause", "officialTitle"):
            continue
        elif m == "action":
            p = html("p", "approved")
            conv.fill(p, c, footer)
            footer.append(p)
        elif m in ("signatures", "signature", "legislativeHistory"):
            footer.extend([conv.note(c)] if m == "legislativeHistory" else signatures(conv, c))
        else:
            f = Flow(conv)
            f.child(c)
            f.end()
            art.extend(f.out)
    for c in kids(el):
        if name(c) == "legislativeHistory":
            footer.append(conv.note(c))
    if len(footer):
        art.append(footer)
    localize(art)
    return art, conv.unknown


def localize(art) -> None:
    """A link is `#…` only where the provision is in the file; an excerpt cites the rest by path."""
    ids = {e.get("id") for e in art.iter() if e.get("id")}
    for a in art.iter(H + "a"):
        h = a.get("href") or ""
        if h.startswith("#") and a.get("data-law") != "footnote-ref" and h[1:].split(":")[0] not in ids:
            a.set("href", f"{art.get('data-doc')}/{h[1:]}")


def say(p, words: str) -> None:
    if len(p):
        p[-1].tail = (p[-1].tail or "") + words
    else:
        p.text = (p.text or "") + words


def signatures(conv, el) -> list:
    out = conv.flow(el)
    for p in out:
        if p.tag == H + "p":
            p.set("data-law", "signature")
    return out


BLOCKS = {H + n for n in ("section", "header", "footer", "aside", "blockquote", "nav", "ol", "ul", "li", "p", "table",
                          "caption", "thead", "tbody", "tfoot", "tr", "h1", "h2", "h3", "h4", "h5", "h6")}

VOID = {H + "br", H + "img", H + "col"}


def lines(el) -> None:
    """A line for each block, and an end tag for each empty element. White space between blocks has no meaning in the format."""
    for c in el:
        if not len(c) and not c.text and c.tag not in VOID:
            c.text = ""  # written <span></span>, which an HTML parser reads as empty
        if c.tag in BLOCKS and not (c.tail or "").strip():
            c.tail = "\n"
        lines(c)


def document(article, title: str, stylesheet: str = "../css/uscode.css", meta: dict | None = None):
    root = html("html", lang="en")
    head = html("head")
    head.append(html("meta", charset="utf-8"))
    t = html("title")
    t.text = title
    head.append(t)
    head.append(html("meta", name="viewport", content="width=device-width, initial-scale=1"))
    head.append(html("link", rel="canonical", href=article.get("data-doc")))
    for k, v in (meta or {}).items():
        for one in v if isinstance(v, list) else [v]:
            head.append(html("meta", name=k, content=one))
    head.append(html("link", rel="stylesheet", href=stylesheet))
    root.append(head)
    body = html("body")
    main = html("main")
    main.append(article)
    lines(article)
    body.append(main)
    root.append(body)
    return root
