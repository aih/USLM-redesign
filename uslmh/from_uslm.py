"""USLM 1 or 2 to the XHTML form.

`convert(element, doc)` takes a law, resolution or Code title, or one level of
one, and returns a `<uslm-doc>`. `document(article, title)` wraps it in a page.
"""

from __future__ import annotations

import re

from lxml import etree

from .contents import entries, nest
from .ids import BIG, PREFIX, SMALL, Paths, clean, designator, segment, slug
from .names import H, U, html, is_note_mark, law, uslm

KIND = {k: k for k in (*BIG, "section", *SMALL, "level")} | {
    "appropriations": "appropriation", "courtRule": "rule", "reorganizationPlan": "plan",
    "reorganizationPlans": "level", "courtRules": "level", "compiledAct": "level",
}
TEXT = {"chapeau", "content", "continuation", "text"}
NOTES = {"note", "statutoryNote", "editorialNote", "changeNote", "sourceCredit", "effectiveDateNote", "uscNote",
         "authority", "organizationNote", "explanationNote", "citationNote", "legislativeHistory"}
#: USLM inline element → the element written for it
INLINE = {"i": "i", "b": "b", "sup": "sup", "sub": "sub", "term": "dfn", "proviso": "uslm-proviso",
          "shortTitle": "uslm-short-title", "quotedText": "q"}
#: Entries of a table of contents, also found with no `toc` around them.
ITEMS = {"referenceItem", "groupItem", "headingItem", "tocItem"}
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
            for tag, attrs in self.open:
                child = html(tag, **attrs)
                node.append(child)
                node = child

    def text(self, s: str | None) -> None:
        s = tidy(s)
        if not s or (self.p is None and not s.strip()):
            return
        self.begin()
        add_text(self.deepest(), s)

    def inline(self, el, tag: str, **attrs) -> None:
        self.begin()
        self.deepest().append(html(tag, **attrs))
        self.open.append((tag, attrs))
        self.walk(el)
        if self.p is not None:
            node = self.deepest()
            if not node.text and not len(node) and not tag.startswith("uslm-"):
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

    def contents(self, made: list) -> None:
        """A table of contents and the notes set in it."""
        self.block(made[0] if made else None)
        self.out += made[1:]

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
                self.inline(c, "q", cite=origin)
        elif n == "ref":
            if "footnoteRef" in (c.get("class") or ""):
                self.leaf(conv.marker(c))
            elif c.get("href"):
                self.inline(c, "a", href=conv.href(c.get("href")) + conv.of_note(c),
                            **conv.et_seq(c.get("href")))
            else:
                self.walk(c)
        elif n == "a" and c.get("href"):
            self.inline(c, "a", href=conv.href(c.get("href")))
        elif n in ("date", "approvedDate"):
            if re.fullmatch(r"\d{4}-\d\d-\d\d", c.get("date") or ""):
                self.inline(c, "time", datetime=c.get("date"))
            else:
                self.walk(c)
        elif n == "amendingAction":
            self.inline(c, "uslm-verb", type=c.get("type"))
        elif n in INLINE:
            self.inline(c, INLINE[n])
        elif n == "inline" and "smallCaps" in (c.get("class") or "").split() and self.open_heading is False:
            self.inline(c, "uslm-sc")
        elif n == "page":
            self.leaf(conv.page(c))
        elif n == "br":
            self.leaf(html("br"))
        elif n in ("sidenote", "footnote", "endnote") or (n == "note" and c.get("type") == "footnote"):
            self.asides.append(conv.aside(c, "sidenote" if n == "sidenote" else "footnote"))
        elif n in ("toc", "index"):
            self.contents(conv.toc(c))
        elif n in ITEMS:
            first = not any(isinstance(x.tag, str) and name(x) in ITEMS for x in c.itersiblings(preceding=True))
            self.contents(conv.toc(c.getparent()) if first else [])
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
                    x.tag = U + "cross-heading"
                    x.attrib.pop("data-cont", None)
            self.block(None)
            self.out += f
        elif n in NOTES or n == "notes":
            self.block(conv.note(c))
        elif n == "math":
            self.leaf(conv.verbatim(c))
        elif n == "num" and name(c.getparent()) in ("footnote", "note"):
            pass
        elif n == "num":
            self.inline(c, "uslm-num")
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
    return any(name(d) in KIND or name(d) in ("p", "toc", "referenceItem", "table", "list", "crossHeading", "layout", "notes")
               for d in kids_deep(el))


def prune(el) -> None:
    """Drop wrappers left empty where a block split them, and spaces at the ends."""
    for d in list(el.iter()):
        if d is not el and d.tag not in (H + "br", H + "img") and d.tag != U + "page" \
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
    while not (first.text or "").strip() and len(first) and first[0].tag != U + "page":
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
        """`26 U.S.C. 3304 note` is a note under section 3304; USLM's href is the section's, or the title's for `51 U.S.C. note`."""
        h = ref.get("href")
        cites = re.search(r"\bnotes?\b", "".join(ref.itertext())) or re.match(r",? notes?\b", ref.tail or "")
        return ":note" if cites and re.match(r"/us/usc/t[^/]+(/|$)", h.strip()) else ""

    def marker(self, el):
        a = html("a", href="#" + el.get("idref", ""), role="doc-noteref")
        a.text = "".join(el.itertext()).strip()
        return a

    def page(self, el):
        ident = re.sub(r"[\u2010-\u2015]", "-", el.get("identifier") or "")
        s = uslm("page", role="doc-pagebreak")
        label = tidy("".join(el.itertext())).strip()
        s.set("label", label or "?")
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

    def aside(self, el, kind: str):
        a = uslm(kind, id=(el.get("id") if kind == "footnote" else None))
        if kind == "footnote":
            a.set("role", "doc-footnote")
        num = next((c for c in kids(el) if name(c) == "num"), None)
        a.extend(self.flow(el))
        if num is not None and len(a):
            s = uslm("num")
            s.text = tidy("".join(num.itertext())).strip()
            s.tail = " " + (a[0].text or "").lstrip()
            a[0].text = None
            a[0].insert(0, s)
        return a

    # ---- levels

    def level(self, el):
        n = name(el)
        kind = KIND[n]
        sec = uslm(kind)
        if el.get("status"):
            sec.set("status", el.get("status"))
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
            s = uslm("num")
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
                footer = uslm("source-credit")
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
        group(sec, self)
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
        elif kind in ("appropriation", "level") and head is not None and slug(heading_words(head)):
            path = "/".join(self.path) + f":under({slug(heading_words(head))})"
        else:
            return
        path = self.paths.take(path)
        sec.set("id", path)
        if self.guids and el.get("id"):
            sec.set("data-guid", el.get("id"))
        if num is not None and num.get("endValue"):
            sec.set("through", re.sub(r"[^/]+$", segment(kind, clean(num.get("endValue"))), path))
        self.path = [path]
        if kind != "section" and kind not in SMALL and kind != "level":
            self.big = [path]

    def first_unnumbered(self, el) -> bool:
        if "s1" in self.paths.seen or self.numbered_one:
            return False
        return True

    numbered_one = False
    editorial = False
    guids = False

    # ---- notes, tables, lists

    def note(self, el):
        n = name(el)
        if n == "notes":
            box = uslm("notes")
            for c in kids(el):
                box.append(self.note(c)) if name(c) in NOTES else box.extend(self.flow(c))
            return box
        if n == "sourceCredit":
            f = uslm("source-credit")
            f.extend(self.flow(el))
            return f
        s = uslm("note")
        topic = el.get("topic") or ("legislativeHistory" if n == "legislativeHistory" else None)
        if topic:
            s.set("topic", re.sub(r"(?<=[a-z])([A-Z])", lambda m: "-" + m[1].lower(), topic))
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
        t = html("table", role="presentation")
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

    def toc(self, el) -> list:
        """`<uslm-toc>`: a list of links, nested as the levels are, and after it the notes set in the table."""
        inside = any(name(a) in ("section", "quotedContent") for a in el.iterancestors())
        toc = uslm("toc", origin="editorial" if self.editorial and not inside else None)
        after: list = []
        for c in kids(el):
            if name(c) in ("heading", "subheading"):
                h = uslm("cross-heading")
                self.fill(h, c, after)
                toc.append(h)
        rows = entries(el)
        lists = [html("ol")]
        for r, depth in zip(rows, nest(rows)):
            if "head" in r:
                h = self.toc_head(r["head"], after)
                # The head stands over the entries under the last one, or over the table.
                if len(h):
                    lists[-1][-1].append(h) if len(lists[-1]) else toc.append(h)
                continue
            del lists[depth + 1:]
            while len(lists) <= depth:
                lists.append(html("ol"))
                lists[-2][-1].append(lists[-1])
            lists[-1].append(self.toc_entry(r, after))
        if len(lists[0]):
            toc.append(lists[0])
        for c in el.iter("{*}sidenote"):
            after.append(self.aside(c, "sidenote"))
        return [toc, *after] if len(lists[0]) else after

    def toc_head(self, el, after: list):
        h = uslm("toc-head")
        for c in kids(el) or [el]:
            cell = html("span")
            self.fill(cell, c, after)
            if "".join(cell.itertext()).strip():
                if len(h):
                    h[-1].tail = " "
                h.append(cell)
        return h

    def toc_entry(self, r: dict, after: list):
        gone = re.match(r"\W*(repealed|omitted|transferred|renumbered|reserved|terminated)\b", r["title"], re.I)
        li = html("li", data_kind=r["kind"], data_status=gone[1].lower() if gone else None)
        link = html("a", href=self.href(r["link"])) if r["link"] else html("span")
        li.append(link)
        marks: list = []
        num, label, *locators = r["cells"]
        for part, cell in (("num", num), ("label", label), *(("locator", x) for x in locators)):
            box = uslm(part)
            if cell is not None:
                # The entry is one link, so a reference inside it is its words.
                inner: list = []
                self.fill(box, without(cell, "sidenote"), inner)
                after += [x for x in inner if law(x) == "footnote"]
                marks += [x for x in box if is_note_mark(x) or law(x) == "page"]
                for x in list(box.iter(H + "a", U + "page")):
                    unwrap(x, keep=not is_note_mark(x) and law(x) != "page")
            if not "".join(box.itertext()).strip():
                continue
            if part == "locator":
                li.append(box)
                link.tail = " "
            elif part == "num":
                link.append(box)
                box.tail = " "
            else:
                add_text(link, box.text or "")
                for x in list(box):
                    link.append(x)
        said = link.text or ""
        if num is None and (m := re.match(r"[“\"\s]*(?:sub)?(?:chapter|part|title|division)\s+\S+?\s*—", said, re.I)):
            box = uslm("num")
            box.text, box.tail, link.text = m[0], " " + said[m.end():].lstrip(), None
            link.insert(0, box)
        for x in marks:
            x.tail = None
            li.append(x)
        for x in r["el"].iter("{*}page"):
            if not any(name(a) in ("designator", "label", "target", "column") for a in x.iterancestors()) and \
                    next(a for a in x.iterancestors() if name(a) in ("referenceItem", "groupItem", "tocItem")) is r["el"]:
                li.append(self.page(x))
        return li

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


def heading_words(head) -> str:
    """The words of a heading, without the marginal notes and footnotes set in it."""
    return "".join(without(head, "sidenote", "footnote", "page").itertext())


def group(sec, conv: Converter) -> None:
    """Lists that begin again under parallel headings, each written as an unnumbered level with its heading.

        <p>Fiscal year 1997:</p> (A) (B) <p>Fiscal year 1998:</p> (A) (B)

    The headings are the same words but for a figure or a letter, and the lists
    under them begin with the same number. Any other text between lists stays a `p`.
    """
    kids_ = list(sec)
    # A `p` with a page mark and no words separates nothing.
    said_ = [i for i, c in enumerate(kids_) if not (c.tag == H + "p" and not "".join(c.itertext()).strip())]
    pairs = [(a, b) for a, b in zip([None, *said_], said_)
             if law(kids_[b]) in SMALL and (a is None or law(kids_[a]) not in SMALL)]
    lists = [b for _, b in pairs]
    heads = [kids_[a] for a, _ in pairs if a is not None]
    if len(lists) < 2 or len(heads) != len(lists) or any(h.tag != H + "p" or "data-cont" in h.attrib for h in heads):
        return
    said = ["".join(h.itertext()).strip() for h in heads]
    alike = {re.sub(r"\d+|\b[a-z]$", "#", w.lower().rstrip(":. ")) for w in said}
    first = {designator("".join(next(kids_[i].iter(U + "num"), kids_[i]).itertext())) for i in lists}
    if len(alike) > 1 or "#" not in min(alike) or len(set(said)) < len(said) or len(first) > 1 or \
            any(len(w.split()) > 8 or w.endswith((".", ";", ",")) for w in said):
        return
    for n, (start, h) in enumerate(zip(lists, heads)):
        end = kids_.index(heads[n + 1]) if n + 1 < len(heads) else next(
            (i for i in range(start, len(kids_)) if law(kids_[i]) in ("source-credit", "notes")), len(kids_))
        start = kids_.index(h) + 1
        box = uslm("level")
        h.addprevious(box)
        words = html(f"h{min(conv.rank[-1] + 2, 6)}")
        words.text = h.text
        words.extend(list(h))
        sec.remove(h)
        box.append(words)
        box.extend(kids_[start:end])
        if sec.get("id"):
            old = sec.get("id")
            box.set("id", conv.paths.take(f"{old}:under({slug(said[n])})"))
            for child in box:
                was = child.get("id") or ""
                if law(child) not in SMALL or not was.startswith(old + "/"):
                    continue
                # `s1/a~2`, a repeat of a number in the list above, is `s1:under(…)/a`.
                now = conv.paths.take(box.get("id") + re.sub(r"~\d+$", "", was[len(old):]))
                for e in child.iter():
                    for a in ("id", "through"):
                        v = e.get(a) or ""
                        if v == was or v.startswith((was + "/", was + ":")):
                            e.set(a, now + v[len(was):])


def without(el, *names):
    copy = etree.fromstring(etree.tostring(el, with_tail=False))
    for x in [x for x in copy.iter() if isinstance(x.tag, str) and name(x) in names]:
        prev = x.getprevious()
        if x.tail:
            if prev is not None:
                prev.tail = (prev.tail or "") + x.tail
            else:
                x.getparent().text = (x.getparent().text or "") + x.tail
        x.tail = None
        x.getparent().remove(x)
    return copy


def unwrap(el, keep: bool) -> None:
    """Take a tag out, with its words or without them."""
    parent, prev = el.getparent(), el.getprevious()
    s = ("".join(el.itertext()) if keep else "") + (el.tail or "")
    el.tail = None
    parent.remove(el)
    if prev is not None:
        prev.tail = (prev.tail or "") + s
    else:
        parent.text = s if parent.text is None else parent.text + s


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


#: Titles of the Code enacted as law, tables of contents included (listed under 1 U.S.C. 204).
POSITIVE_LAW = {"1", "3", "4", "5", "9", "10", "11", "13", "14", "17", "18", "23", "28", "31", "32", "35", "36", "37",
                "38", "39", "40", "41", "44", "46", "49", "51", "54"}


def sections(el):
    for s in el.iter("{*}section"):
        if not any(name(a) in ("quotedContent", "note", "notes") for a in s.iterancestors()):
            yield s


# `Online@119-154`, in the `docPublicationName` of a title of the Code
RELEASE = re.compile(r"@(\d+-\d+(?:not\d+)*(?:u\d+)?)")


def convert(el, doc: str, guids: bool = False) -> tuple:
    """A `<uslm-doc>` for a document or for one level of it, and what was not recognized.

    `guids` keeps each level's USLM `@id` as `data-guid`.
    """
    n = name(el)
    conv = Converter(doc)
    conv.guids = guids
    conv.editorial = "/usc/" in doc and doc.rsplit("/t", 1)[-1] not in POSITIVE_LAW
    conv.restarts = restarts(el)
    conv.numbered_one = any(
        (c.get("value") or "") == "1" for s in sections(el) for c in kids(s) if name(c) == "num")
    art = uslm("doc", type=DOC_KIND.get(n, "act" if "/usc/" not in doc else "code"), path=conv.doc)
    # The name is in the `meta` of a title's file, above any level being converted.
    meta = next((c for c in kids(el.getroottree().getroot()) if name(c) == "meta"), None) if "/usc/" in doc else None
    named = next(meta.iter("{*}docPublicationName"), None) if meta is not None else None
    printed = RELEASE.search(named.text or "") if named is not None else None
    if printed:
        art.set("release", printed[1])
    if n in KIND:
        art.append(conv.level(el))
        localize(art)
        return art, conv.unknown
    main = next((c for c in kids(el) if name(c) == "main"), el)
    header = html("header")
    for lt in main.iter("{*}officialTitle"):
        p = uslm("long-title")
        conv.fill(p, lt, header)
        header.insert(0, p)
        for c in lt.getparent():
            if name(c) == "sidenote":
                header.append(conv.aside(c, "sidenote"))
        break
    preface = next((c for c in kids(el) if name(c) == "preface"), None)
    if preface is not None:
        p = uslm("number")
        for c in kids(preface):
            p.append(conv.page(c)) if name(c) == "page" else say(p, re.sub(r"\s+", " ", "".join(c.itertext())).strip() + " ")
        header.insert(0, p)
    for tag, kind in (("enactingFormula", "enacting"), ("resolvingClause", "resolving")):
        e = next((c for c in kids(main) if name(c) == tag), None)
        if e is not None:
            p = uslm(kind)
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
            p = uslm("approved")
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
    link_contents(art, ids)
    for a in art.iter(H + "a"):
        h = a.get("href") or ""
        if h.startswith("#") and not is_note_mark(a) and h[1:].split(":")[0] not in ids:
            a.set("href", f"{art.get('path')}/{h[1:]}")


def link_contents(art, ids: set) -> None:
    """Link each entry of a table of contents to the level of its kind and number, nearest the table."""
    ends: dict = {}
    for i in ids:
        ends.setdefault(i.rsplit("/", 1)[-1], []).append(i)
    for toc in art.iter(U + "toc"):
        above = [a for a in toc.iterancestors()]
        if any(a.tag == H + "blockquote" for a in above):
            continue
        near = [a.get("id") for a in above if a.get("id")]
        for li in toc.iter(H + "li"):
            entry = li[0]
            if not len(entry) or law(entry[0]) != "num":
                continue
            first, _, last = designator("".join(entry[0].itertext())).partition(".to.")
            if entry.tag == H + "a":
                through(li, last)
                continue
            step = segment(li.get("data-kind") or "", first)
            parent = li.getparent().getparent()
            holder = (parent[0].get("href") or "")[1:] if parent.tag == H + "li" else ""
            found = ends.get(step, []) if li.get("data-kind") in PREFIX else []
            best = [i for i in found if holder and i.startswith(holder + "/")] or \
                [i for n in near for i in found if i.startswith(n.rsplit("/", 1)[0] + "/")][:1] or found
            if len(best) == 1 or best and not holder:
                entry.tag = H + "a"
                entry.set("href", "#" + min(best, key=len))
                through(li, last)


def through(li, last: str) -> None:
    """`Secs. 30 to 33. Repealed`: the entry links to the first section and names the last."""
    if last and re.fullmatch(r"[\w-]+", last) and li.get("data-kind") in PREFIX:
        li.set("data-through", re.sub(r"[^/#]+$", segment(li.get("data-kind"), last), li[0].get("href")))


def say(p, words: str) -> None:
    if len(p):
        p[-1].tail = (p[-1].tail or "") + words
    else:
        p.text = (p.text or "") + words


def signatures(conv, el) -> list:
    out = conv.flow(el)
    for p in out:
        if p.tag == H + "p":
            p.tag = U + "signature"
            p.attrib.pop("data-cont", None)
    return out


BLOCKS = {H + n for n in ("header", "footer", "blockquote", "ol", "ul", "li", "p", "table",
                          "caption", "thead", "tbody", "tfoot", "tr", "h1", "h2", "h3", "h4", "h5", "h6")}
INLINE_LAW = {U + n for n in ("num", "locator", "op", "verb", "old", "new", "at", "through", "proviso", "short-title", "sc", "page")}
VOID = {H + "br", H + "img", H + "col"}


def lines(el) -> None:
    """A line for each block, and an end tag for each empty element. White space between blocks has no meaning in the format."""
    for c in el:
        if not len(c) and not c.text and c.tag not in VOID:
            c.text = ""  # written <span></span>, which an HTML parser reads as empty
        if (c.tag in BLOCKS or c.tag.startswith(U) and c.tag not in INLINE_LAW) and not (c.tail or "").strip():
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
    head.append(html("link", rel="canonical", href=article.get("path")))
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
