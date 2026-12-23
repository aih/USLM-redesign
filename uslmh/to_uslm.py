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

U = "{http://schemas.gpo.gov/xml/uslm}"
H = "{http://www.w3.org/1999/xhtml}"
KIND = {"appropriation": "appropriations", "rule": "courtRule", "plan": "reorganizationPlan"}
INLINE = {"i": "i", "b": "b", "sup": "sup", "sub": "sub", "dfn": "term", "q": "quotedText"}
SPAN = {"proviso": "proviso", "num": "num"}
VERB = {"strike": "delete", "replace": "delete", "insert": "insert", "redesignate": "redesignate",
        "repeal": "repeal", "restate": "amend", "amend": "amend"}
BLOCK = {"blockquote", "table", "nav", "ul", "ol", "figure", "aside", "section", "footer"}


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
            n, law = tag(c), c.get("data-law")
            if law == "page":
                page = make("page", identifier=f"/us/{c.get('id')}" if (c.get("id") or "").startswith("stat/") else None)
                page.text = c.get("data-page")
                target.append(page)
            elif law == "op":
                self.op(target, c)
            elif law == "verb":
                self.wrap(target, c, make("amendingAction", type=c.get("data-op")))
            elif law == "footnote-ref":
                self.wrap(target, c, make("ref", **{"class": "footnoteRef", "idref": c.get("href")[1:]}))
            elif n in ("a", "span") and law in ("old", "new", "at"):
                self.inline(target, c)
            elif n == "a":
                h = self.href(c.get("href"))
                self.wrap(target, c, make("ref", href=h + "/etseq" if c.get("data-extent") == "et-seq" else h))
            elif n == "time":
                self.wrap(target, c, make("date", date=c.get("datetime")))
            elif n == "cite":
                self.wrap(target, c, make("shortTitle"))
            elif law == "sc":
                self.wrap(target, c, make("inline", **{"class": "smallCaps"}))
            elif n == "span" and law in SPAN:
                self.wrap(target, c, make(SPAN[law]))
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
        kind = c.get("data-op")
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
        kind = sec.get("data-law")
        el = make(KIND.get(kind, kind), identifier=f"{self.doc}/{sec.get('id')}" if sec.get("id") else None,
                  status=sec.get("data-status"))
        kids = list(sec)
        i = 0
        heads = []
        while i < len(kids) and (kids[i].get("data-law") == "num" or re.fullmatch(r"h\d", tag(kids[i]))):
            heads.append(kids[i])
            i += 1
        for h in heads:
            if h.get("data-law") == "num":
                el.append(self.num(h))
                continue
            inner = next((c for c in h if c.get("data-law") == "num" and c.getprevious() is None and not h.text), None)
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
        self.body(el, kids[i:])
        return el

    def num(self, span):
        el = make("num", value=designator("".join(span.itertext())) or None)
        self.inline(el, span)
        return el

    def body(self, el, kids: list) -> None:
        """Text blocks between levels, named by where they stand."""
        at = [i for i, k in enumerate(kids) if k.tag == H + "section" and k.get("data-law") in LEVELS]
        run: list = []

        def flush(where: int) -> None:
            if not run:
                return
            n = "content" if not at else "chapeau" if where <= at[0] else "continuation"
            notes = [r for r in run if tag(r) == "aside" and r.get("data-law") == "sidenote"]
            if len(notes) == len(run):
                for r in run:
                    el.append(self.aside(r))
            else:
                box = make(n)
                self.blocks(box, run)
                el.append(box)
            run.clear()

        for i, k in enumerate(kids):
            law = k.get("data-law")
            if i in at:
                flush(i)
                el.append(self.level(k))
            elif tag(k) == "footer" and law == "source-credit":
                flush(i)
                credit = make("sourceCredit")
                self.blocks(credit, list(k))
                el.append(credit)
            elif tag(k) == "aside" and law == "notes":
                flush(i)
                el.append(self.notes(k))
            else:
                run.append(k)
        flush(len(kids))

    def blocks(self, box, run: list) -> None:
        """`p` elements and blocks as mixed content; `data-cont` rejoins a split sentence."""
        starts = [r for r in run if tag(r) == "p" and "data-cont" not in r.attrib]
        many = len(starts) > 1 or any(r.get("data-law") for r in starts)
        cur = box
        for r in run:
            n, law = tag(r), r.get("data-law")
            if n == "p":
                if "data-cont" in r.attrib:
                    self.inline(cur, r)
                elif many or law:
                    cur = make("crossHeading" if law == "cross-heading" else "p")
                    self.inline(cur, r)
                    box.append(cur)
                else:
                    cur = box
                    self.inline(box, r)
            elif n == "blockquote":
                q = make("quotedContent", origin=r.get("cite"))
                self.body_of_quote(q, list(r))
                cur.append(q)
            elif n == "aside" and law in ("sidenote", "footnote"):
                cur.append(self.aside(r))
            elif n == "section" and law in LEVELS:
                box.append(self.level(r))
            elif n == "aside" and law == "notes":
                box.append(self.notes(r))
            elif law == "note":
                box.append(self.note(r))
            elif n == "nav":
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
            if k.tag == H + "section" and k.get("data-law") in LEVELS:
                self.blocks(q, run)
                run = []
                q.append(self.level(k))
            else:
                run.append(k)
        self.blocks(q, run)

    def aside(self, r):
        a = make(r.get("data-law"), id=r.get("id"))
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
            box.append(self.note(n)) if n.get("data-law") == "note" else self.blocks(box, [n])
        return box

    def note(self, r):
        topic = r.get("data-topic")
        n = make("note", topic=re.sub(r"-(\w)", lambda m: m[1].upper(), topic) if topic else None)
        kids = list(r)
        if kids and re.fullmatch(r"h\d", tag(kids[0])):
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
        for li in r.iter(H + "li"):
            item = make("referenceItem")
            num = next((c for c in li if c.get("data-law") == "num"), None)
            d = make("designator")
            d.text = "".join(num.itertext()) if num is not None else ""
            label = make("label")
            label.text = "".join(li.itertext())[len(d.text):].strip()
            if num is not None:
                item.append(d)
            item.append(label)
            for pg in li.iter(H + "span"):
                if pg.get("data-law") == "page":
                    holder = make("x")
                    wrapper = etree.Element(H + "p")
                    wrapper.append(etree.fromstring(etree.tostring(pg, with_tail=False)))
                    self.inline(holder, wrapper)
                    label.append(holder[0])
            t.append(item)
        return t

    def table(self, r):
        if r.get("data-law") == "columns":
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
        if any(tag(x) in ("p", *BLOCK) for x in c):
            self.blocks(cell, list(c))
        else:
            self.inline(cell, c)


def convert(article) -> list:
    """The levels of an `<article>`, each as a USLM 2 element."""
    copy = etree.fromstring(etree.tostring(article, with_tail=False))
    back = Back(article.get("data-doc"))
    return [back.level(s) for s in copy if s.tag == H + "section" and s.get("data-law") in LEVELS]


def document(article):
    """A whole law as `<pLaw>`, or the one level of an excerpt."""
    levels = convert(article)
    m = re.match(r"/us/pl/(\d+)/(\w+)$", article.get("data-doc") or "")
    if not m:
        if len(levels) == 1:
            return levels[0]
        root = make("uscDoc", identifier=article.get("data-doc"))
        root.append(make("main"))
        root[0].extend(levels)
        return root
    copy = etree.fromstring(etree.tostring(article, with_tail=False))
    back = Back(article.get("data-doc"))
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
        if tag(part) == "section" and part.get("data-law") in LEVELS:
            main.append(levels.pop())
            continue
        for c in part if tag(part) in ("header", "footer") else [part]:
            outer, inner = names.get(c.get("data-law") or "", (None, None))
            if outer is None or tag(c) != "p":
                back.blocks(main, [c])
                continue
            el = make(outer)
            main.append(el) if outer != "preface" else root.insert(1, el)
            if inner:
                el.append(make(inner))
                el = el[0]
            back.inline(el, c)
    return root
