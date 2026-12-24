"""Write examples/: provisions of the Code and laws in the XHTML form, and their USLM.

    python analysis/make_examples.py

Reads the corpus (analysis/corpus.py). Each example is one section, or one
short law, chosen for the structures it holds.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from lxml import etree

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parent.parent)]
from corpus import ROOT  # noqa: E402
from round_trip import documents  # noqa: E402
from uslmh import from_uslm, instructions  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "examples"
CODE = [
    ("usc16-v2.xml", "/us/usc/t16/s45f"),       # subsections to clauses, notes, source credit
    ("usc42.xml", "/us/usc/t42/s1983"),         # a section of one text block
    ("usc18.xml", "/us/usc/t18/s1030"),         # definitions, text after a list
    ("usc05.xml", "/us/usc/t5/s3132"),          # a second list in the same sentence
    ("usc49-v2.xml", "/us/usc/t49/s20140"),     # a number set on its parent's line, a table of sources
]
LAWS = [
    ("STATUTE-137.xml", "/us/pl/118/34"),       # titles, a table of contents, amendments of the Code
    ("STATUTE-124.xml", "/us/pl/111/144"),      # amendments of an Act
    ("STATUTE-64.xml", "/us/pl/81/8"),          # an unnumbered section with a proviso
]
#: One level of a law, by its id in the XHTML form of the whole law.
EXCERPTS = [
    ("STATUTE-110.xml", "/us/hconres/104/178", "s104", "hconres-104-178-s104"),  # a budget resolution: lists under “Fiscal year 1997:”
    ("STATUTE-136.xml", "/us/pl/117/328", "dE/tIII", "pl-117-328-dE-tIII"),      # a title of an appropriations act
]


def write(name: str, article, title: str, css: str) -> None:
    page = from_uslm.document(article, title, f"../css/{css}")
    (OUT / f"{name}.xhtml").write_bytes(etree.tostring(page, encoding="utf-8") + b"\n")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    huge = etree.XMLParser(huge_tree=True)
    for file, ident in CODE:
        root = etree.parse(ROOT / file, huge).getroot()
        el = next(e for e in root.iter("{*}section") if e.get("identifier") == ident)
        art, _ = from_uslm.convert(el, root.get("identifier"))
        t, s = re.match(r"/us/usc/t(\w+)/s(.+)", ident).groups()
        write(f"usc-t{t}-s{s}", art, f"{t} U.S.C. {s}", "uscode.css")
        (OUT / f"usc-t{t}-s{s}.uslm.xml").write_bytes(etree.tostring(el, with_tail=False, encoding="utf-8") + b"\n")
    for file, ident in LAWS:
        root = etree.parse(ROOT / file, huge).getroot()
        doc, law = next((d, e) for d, e in documents(root) if d == ident)
        art, _ = from_uslm.convert(law, doc)
        instructions.annotate(art)
        name = "pl-" + "-".join(ident.split("/")[3:])
        title = law.findtext(".//{http://purl.org/dc/elements/1.1/}title") or ident
        write(name, art, re.sub(r"\s+", " ", title), "statutes.css")
        (OUT / f"{name}.uslm.xml").write_bytes(etree.tostring(law, with_tail=False, encoding="utf-8") + b"\n")
    for file, ident, path, name in EXCERPTS:
        root = etree.parse(ROOT / file, huge).getroot()
        doc, law = next((d, e) for d, e in documents(root) if d == ident)
        art, _ = from_uslm.convert(law, doc)
        level = next(e for e in art.iter() if e.get("id") == path)
        words = "".join("".join(level.itertext()).split())
        source = next(e for e in law.iter("{*}" + level.tag.split("uslm-")[1])
                      if "".join("".join(from_uslm.convert(e, doc)[0].itertext()).split()) == words)
        for part in list(art):
            art.remove(part)
        art.append(level)
        level.tail = None
        write(name, art, f"{ident}/{path}", "statutes.css")
        (OUT / f"{name}.uslm.xml").write_bytes(etree.tostring(source, with_tail=False, encoding="utf-8") + b"\n")


if __name__ == "__main__":
    main()
