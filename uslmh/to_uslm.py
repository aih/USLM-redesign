"""The XHTML form back to USLM 2.

What USLM names and the XHTML form leaves to position is worked out again:
`chapeau`, `content` and `continuation` from where a text block stands among
the levels, num/@value and @identifier from the `id`. Style classes, GUIDs and
the vendor's typesetting codes are not in the XHTML form and are not written.
"""

from __future__ import annotations

import re

from lxml import etree

from .ids import LEVELS, designator
from .names import H, is_heading, is_note_mark, law

U = "{http://schemas.gpo.gov/xml/uslm}"
KIND = {"appropriation": "appropriations", "rule": "courtRule", "plan": "reorganizationPlan"}
INLINE = {"i": "i", "b": "b", "sup": "sup", "sub": "sub", "dfn": "term", "q": "quotedText"}
OPERAND = {"old", "new", "at", "through"}
LAW = {"proviso": "proviso", "num": "num", "short-title": "shortTitle"}
VERB = {"strike": "delete", "replace": "delete", "insert": "insert", "redesignate": "redesignate",
        "repeal": "repeal", "restate": "amend", "amend": "amend"}
BLOCK = {"blockquote", "table", "ul", "ol", "figure"}
BLOCK_LAW = {*LEVELS, "toc", "notes", "note", "sidenote", "footnote", "source-credit", "cross-heading"}


def tag(el) -> str:
    return etree.QName(el).localname


def make(n: str, **attrs):
    el = etree.Element(U + n, nsmap={None: U[1:-1]})
    for k, v in attrs.items():
        if v is not None:
            el.set(k, v)
    return el


def add_text(el, s: str | None) -> None:
    if s:
        if len(el):
            el[-1].tail = (el[-1].tail or "") + s
        else:
            el.text = (el.text or "") + s


class Back:
    def __init__(self, doc: str) -> None:
        self.doc = doc

    def href(self, h: str) -> str:
        h = f"{self.doc}/{h[1:]}" if h.startswith("#") else h
        return h.removesuffix(":note")

    def inline(self, target, el) -> None:
        add_text(target, el.text)
        for c in el:
            n, k = tag(c), law(c)
            if k == "page":
                page = make("page", identifier=f"/us/{c.get('id')}" if (c.get("id") or "").startswith("stat/") else None)
                page.text = c.get("label")
                target.append(page)
            elif k == "op":
                self.op(target, c)
            elif k == "verb":
                self.wrap(target, c, make("amendingAction", type=c.get("type")))
            elif is_note_mark(c):
                self.wrap(target, c, make("ref", **{"class": "footnoteRef", "idref": c.get("href")[1:]}))
            elif k in OPERAND:
                # A provision or words the instruction names; USLM marks the quotation alone.
                for x in c.iterchildren(H + "a"):
                    x.attrib.pop("href", None)
                self.inline(target, c)
            elif n == "a" and c.get("href"):
                h = self.href(c.get("href"))
                self.wrap(target, c, make("ref", href=h + "/etseq" if c.get("data-extent") == "et-seq" else h))
            elif n == "time":
                self.wrap(target, c, make("date", date=c.get("datetime")))
            elif k == "sc":
                self.wrap(target, c, make("inline", **{"class": "smallCaps"}))
            elif k in LAW:
                self.wrap(target, c, make(LAW[k]))
            elif n in INLINE:
                self.wrap(target, c, make(INLINE[n]))
            elif n == "br":
                target.append(make("br"))
            else:
                self.inline(target, c)
            add_text(target, c.tail)

    def wrap(self, target, c, el) -> None:
        self.inline(el, c)
        target.append(el)

    def op(self, target, c) -> None:
        """The verbs of an operation, marked again as `amendingAction`."""
        kind = c.get("type")
        first = re.match(r"\w+(?: out)?", c.text or "")
        if first and kind in VERB:
            verb = make("amendingAction", type=VERB[kind])
            verb.text = first.group()
            target.append(verb)
            c.text = c.text[first.end():]
        holder = make("x")
        self.inline(holder, c)
        if kind == "replace":
            for node in [holder, *holder]:
                s = node.text if node is holder else node.tail
                m = re.search(r"\b(inserting|substituting|adding)\b", s or "")
                if m:
                    verb = make("amendingAction", type="insert")
                    verb.text, verb.tail = m[0], s[m.end():]
                    if node is holder:
                        holder.text = s[: m.start()]
                        holder.insert(0, verb)
                    else:
                        node.tail = s[: m.start()]
                        node.addnext(verb)
                    break
        add_text(target, holder.text)
        for x in list(holder):
            target.append(x)

    def level(self, sec):
        kind = law(sec)
        el = make(KIND.get(kind, kind), identifier=f"{self.doc}/{sec.get('id')}" if sec.get("id") else None,
                  status=sec.get("status"), id=sec.get("data-guid"))
        kids = list(sec)
        i = 0
        heads = []
        while i < len(kids) and (law(kids[i]) == "num" or is_heading(kids[i])):
            heads.append(kids[i])
            i += 1
        for h in heads:
            if law(h) == "num":
                el.append(self.num(h))
                continue
            inner = next((c for c in h if law(c) == "num" and c.getprevious() is None and not h.text), None)
            if inner is not None:
                el.append(self.num(inner))
            heading = make("heading")
            copy = etree.fromstring(etree.tostring(h, with_tail=False))
            if inner is not None:
                rest = (copy[0].tail or "").lstrip()
                copy.remove(copy[0])
                copy.text = rest
            self.inline(heading, copy)
            el.append(heading)
        while heads and i < len(kids) and law(kids[i]) == "cross-heading":
            el.append(make("subheading"))
            self.inline(el[-1], kids[i])
            i += 1
        self.body(el, kids[i:])
        return el

    def num(self, span):
        el = make("num", value=designator("".join(span.itertext())) or None)
        self.inline(el, span)
        return el

    def body(self, el, kids: list) -> None:
        """Text blocks between levels, named by where they stand."""
        at = [i for i, k in enumerate(kids) if law(k) in LEVELS]
        run: list = []

        def flush(where: int) -> None:
            if not run:
                return
            n = "content" if not at else "chapeau" if where <= at[0] else "continuation"
            notes = [r for r in run if law(r) == "sidenote"]
            if len(notes) == len(run):
                for r in run:
                    el.append(self.aside(r))
            else:
                box = make(n)
                self.blocks(box, run)
                el.append(box)
            run.clear()

        for i, k in enumerate(kids):
            if i in at:
                flush(i)
                el.append(self.level(k))
            elif law(k) == "source-credit":
                flush(i)
                credit = make("sourceCredit")
                self.blocks(credit, list(k))
                el.append(credit)
            elif law(k) == "notes":
                flush(i)
                el.append(self.notes(k))
            else:
                run.append(k)
        flush(len(kids))

    def blocks(self, box, run: list) -> None:
        """`p` elements and blocks as mixed content; `data-cont` rejoins a split sentence."""
        starts = [r for r in run if tag(r) == "p" and "data-cont" not in r.attrib]
        many = len(starts) > 1 or any(law(r) == "cross-heading" for r in run)
        cur = box
        for r in run:
            n, k = tag(r), law(r)
            if n == "p":
                if "data-cont" in r.attrib:
                    self.inline(cur, r)
                elif many:
                    cur = make("p")
                    self.inline(cur, r)
                    box.append(cur)
                else:
                    cur = box
                    self.inline(box, r)
            elif k == "cross-heading":
                cur = make("crossHeading")
                self.inline(cur, r)
                box.append(cur)
            elif k == "signature":
                cur = make("p")
                self.inline(cur, r)
                box.append(cur)
            elif k == "new":
                self.blocks(cur, list(r))
            elif n == "blockquote":
                q = make("quotedContent", origin=r.get("cite"))
                self.body_of_quote(q, list(r))
                cur.append(q)
            elif k in ("sidenote", "footnote"):
                cur.append(self.aside(r))
            elif k in LEVELS:
                box.append(self.level(r))
            elif k == "notes":
                box.append(self.notes(r))
            elif k == "note":
                box.append(self.note(r))
            elif k == "toc":
                cur.append(self.toc(r))
            elif n == "table":
                cur.append(self.table(r))
            elif n in ("ul", "ol"):
                lst = make("list")
                for li in r:
                    item, content = make("listItem"), make("listContent")
                    self.cell(content, li)
                    item.append(content)
                    lst.append(item)
                cur.append(lst)
            elif n == "figure":
                f = make("figure")
                for img in r.iter(H + "img"):
                    f.append(make("img", src=img.get("src"), alt=img.get("alt")))
                cur.append(f)

    def body_of_quote(self, q, kids: list) -> None:
        run: list = []
        for k in kids:
            if law(k) in LEVELS:
                self.blocks(q, run)
                run = []
                q.append(self.level(k))
            else:
                run.append(k)
        self.blocks(q, run)

    def aside(self, r):
        a = make(law(r), id=r.get("id"))
        for p in r:
            if tag(p) == "p":
                x = make("p")
                self.inline(x, p)
                a.append(x)
            else:
                self.blocks(a, [p])
        return a

    def notes(self, r):
        box = make("notes", type="uscNote")
        for n in r:
            box.append(self.note(n)) if law(n) == "note" else self.blocks(box, [n])
        return box

    def note(self, r):
        topic = r.get("topic")
        n = make("note", topic=re.sub(r"-(\w)", lambda m: m[1].upper(), topic) if topic else None)
        kids = list(r)
        if kids and is_heading(kids[0]):
            h = make("heading")
            self.inline(h, kids.pop(0))
            n.append(h)
        for k in kids:
            if tag(k) == "p" and "data-cont" not in k.attrib:
                p = make("p")
                self.inline(p, k)
                n.append(p)
            elif tag(k) == "p" and len(n):
                self.inline(n[-1], k)
            else:
                self.blocks(n[-1] if len(n) and tag(n[-1]) == "p" else n, [k])
        return n

    def toc(self, r):
        t = make("toc")
        for part in r:
            if law(part) == "cross-heading":
                h = make("heading")
                self.inline(h, part)
                t.append(h)
            elif law(part) == "toc-head":
                t.append(self.toc_head(part))
            elif tag(part) == "ol":
                self.entries(t, part)
        return t

    def toc_head(self, part):
        h = make("headingItem")
        for n, cell in zip(("designator", "label") if len(part) > 1 else ("label",), part):
            h.append(make(n))
            self.inline(h[-1], cell)
        for cell in part[2:]:
            add_text(h[-1], " ")
            self.inline(h[-1], cell)
        return h

    def entries(self, target, ol) -> None:
        """An entry with others under it is a `groupItem`, and one with none a `referenceItem`."""
        for li in ol:
            under = next((c for c in li if tag(c) == "ol"), None)
            item = make("groupItem" if under is not None else "referenceItem", role=li.get("data-kind"))
            link = li[0]
            num = link[0] if len(link) and law(link[0]) == "num" and not (link.text or "").strip() else None
            if num is not None:
                item.append(make("designator"))
                self.inline(item[-1], num)
            copy = etree.fromstring(etree.tostring(link, with_tail=False))
            if num is not None:
                copy.text = (copy[0].tail or "").lstrip()
                copy.remove(copy[0])
            label = make("label")
            if link.get("href"):
                copy.tag = H + "a"
                holder = etree.Element(H + "span")
                holder.append(copy)
                copy = holder
            self.inline(label, copy)
            item.append(label)
            for c in li:
                if law(c) == "locator":
                    item.append(make("target"))
                    self.inline(item[-1], c)
                elif law(c) == "page" or is_note_mark(c):
                    holder = etree.Element(H + "span")
                    holder.append(etree.fromstring(etree.tostring(c, with_tail=False)))
                    self.inline(label, holder)
                elif law(c) == "toc-head":
                    item.append(self.toc_head(c))
            if under is not None:
                self.entries(item, under)
            target.append(item)

    def table(self, r):
        if r.get("role") == "presentation":
            t = make("layout")
            for tr in r.iter(H + "tr"):
                row = make("row")
                for c in tr:
                    col = make("column")
                    self.cell(col, c)
                    row.append(col)
                t.append(row)
            return t
        t = etree.Element(H + "table", nsmap={"xhtml": H[1:-1]})
        order = {"caption": 0, "thead": 1, "tfoot": 2}
        for part in sorted(r, key=lambda x: order.get(tag(x), 3)):
            if tag(part) == "caption":
                cap = etree.SubElement(t, H + "caption")
                self.inline(cap, part)
                continue
            body = etree.SubElement(t, part.tag)
            for tr in part:
                row = etree.SubElement(body, H + "tr")
                for c in tr:
                    cell = etree.SubElement(row, c.tag, {k: v for k, v in c.attrib.items() if k in ("colspan", "rowspan")})
                    self.cell(cell, c)
        return t

    def cell(self, cell, c) -> None:
        if any(tag(x) in ("p", *BLOCK) or law(x) in BLOCK_LAW for x in c):
            self.blocks(cell, list(c))
        else:
            self.inline(cell, c)


def convert(article) -> list:
    """The levels of a `<uslm-doc>`, each as a USLM 2 element."""
    copy = etree.fromstring(etree.tostring(article, with_tail=False))
    back = Back(article.get("path"))
    return [back.level(s) for s in copy if law(s) in LEVELS]


def document(article):
    """A whole law as `<pLaw>`, or the one level of an excerpt."""
    levels = convert(article)
    m = re.match(r"/us/pl/(\d+)/(\w+)$", article.get("path") or "")
    if not m:
        if len(levels) == 1:
            return levels[0]
        root = make("uscDoc", identifier=article.get("path"))
        root.append(make("main"))
        root[0].extend(levels)
        return root
    copy = etree.fromstring(etree.tostring(article, with_tail=False))
    back = Back(article.get("path"))
    root, meta, main = make("pLaw"), make("meta"), make("main")
    for n, v in (("congress", m[1]), ("docNumber", m[2])):
        meta.append(make(n))
        meta[-1].text = v
    root.extend([meta, main])
    names = {"long-title": ("longTitle", "officialTitle"), "enacting": ("enactingFormula", None),
             "resolving": ("resolvingClause", None), "number": ("preface", None),
             "approved": ("action", "actionDescription")}
    levels.reverse()
    for part in copy:
        if law(part) in LEVELS:
            main.append(levels.pop())
            continue
        for c in part if tag(part) in ("header", "footer") else [part]:
            outer, inner = names.get(law(c) or "", (None, None))
            if outer is None:
                back.blocks(main, [c])
                continue
            el = make(outer)
            main.append(el) if outer != "preface" else root.insert(1, el)
            if inner:
                el.append(make(inner))
                el = el[0]
            back.inline(el, c)
    return root
