"""Provision paths: the `id` of every level, built from its designators.

    s4/a/2/B        subparagraph (B) of paragraph (2) of subsection (a) of section 4
    tI/stA          subtitle A of title I
    dC/tIII/s306    section 306, in a law that numbers more than one section 306
    s4/a~2          the second subsection (a) of section 4
    s4/a:lead       the matter of subsection (a) before its first paragraph
"""

from __future__ import annotations

import re

PREFIX = {
    "division": "d", "subdivision": "sd", "title": "t", "subtitle": "st", "chapter": "ch",
    "subchapter": "sch", "part": "pt", "subpart": "spt", "article": "art", "subarticle": "sart",
    "section": "s", "rule": "r", "plan": "plan",
}
BIG = ("title", "subtitle", "chapter", "subchapter", "part", "subpart", "division", "subdivision",
       "article", "subarticle")
SMALL = ("subsection", "paragraph", "subparagraph", "clause", "subclause", "item", "subitem", "subsubitem")
OTHER = ("level", "appropriation", "rule", "plan")
LEVELS = (*BIG, "section", *SMALL, *OTHER)

_DASHES = re.compile(r"[\u2010-\u2015\u2212]")
_KIND = re.compile(
    r"^(?:sec(?:tion|s)?\b\.?|§+|title|subtitle|chapter|subchapter|part|subpart|division|subdivision|"
    r"article|subarticle|rule)\s*", re.I)


def designator(printed: str) -> str:
    """`“(a) ` → `a`; `SEC. 101. ` → `101`; `§ 45a–1.` → `45a-1`."""
    s = re.sub(r"[\s\u202f\u00a0“”\"‘’\[\]]+", " ", printed).strip()
    s = _KIND.sub("", s).strip(" .—–-:;,()*")
    return clean(s)


def clean(value: str) -> str:
    s = _DASHES.sub("-", value.strip())
    return re.sub(r"[\s/~:#()]+", ".", s).strip(".")


def segment(kind: str, value: str) -> str:
    return PREFIX.get(kind, "") + value


def slug(text: str) -> str:
    """A heading as a path word: `Salaries and Expenses` → `salaries-and-expenses`."""
    return re.sub(r"[^a-z0-9]+", "-", _DASHES.sub("-", text).lower()).strip("-")[:80].strip("-")


class Paths:
    """Hands out ids in one document, adding `~2` to a repeated one."""

    def __init__(self) -> None:
        self.seen: dict[str, int] = {}

    def take(self, path: str) -> str:
        n = self.seen[path] = self.seen.get(path, 0) + 1
        return path if n == 1 else f"{path}~{n}"
