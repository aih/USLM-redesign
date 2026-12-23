"""Run with `python -m pytest`. Reads the committed examples and needs no download."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from uslmh import check, compare, from_uslm, ids, instructions, to_uslm  # noqa: E402
from uslmh.find import find  # noqa: E402

H = "{http://www.w3.org/1999/xhtml}"
EXAMPLES = sorted((ROOT / "examples").glob("*.xhtml"))
SCHEMA = etree.RelaxNG(etree.parse(str(ROOT / "schema" / "uslm-h.rng")))


def article(name: str):
    return next(etree.parse(str(ROOT / "examples" / f"{name}.xhtml")).iter(H + "article"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_example_is_valid(path):
    root = etree.parse(str(path)).getroot()
    assert SCHEMA.validate(root), SCHEMA.error_log
    assert check.check(root) == []


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_example_returns_to_uslm(path):
    source = etree.parse(str(path.with_name(path.stem + ".uslm.xml"))).getroot()
    back = to_uslm.document(next(etree.parse(str(path)).iter(H + "article")))
    # The bill's title in `meta` is a USLM `title` element, and the legislative history returns as a note.
    for t in source.iter("{http://purl.org/dc/elements/1.1/}title"):
        t.getparent().remove(t)
        break
    assert set(compare.differences(source, back)) <= {"notes"} if path.stem.startswith("pl-") else \
        compare.differences(source, back) == []


@pytest.mark.parametrize("printed, value", [
    ("“(a) ", "a"), ("SEC. 101. ", "101"), ("§ 45a–1.", "45a-1"), ("TITLE IV—", "IV"), ("(iv)", "iv"), ("§§ 1 to 3.", "1.to.3"),
])
def test_designator(printed, value):
    assert ids.designator(printed) == value


@pytest.mark.parametrize("name, path, begins", [
    ("usc-t16-s45f", "/us/usc/t16/s45f/c/5", "(5)If any individual tract"),
    ("usc-t16-s45f", "s45f/c/2:sentence(last)", "Except for so much of the property"),
    ("usc-t18-s1030", "s1030/a:tail", "shall be punished as provided in subsection (c)"),
    ("usc-t18-s1030", "s1030:term(protected-computer)", "(2)the term “protected computer” means a computer"),
    ("pl-111-144", "s2/b:lead", "Section 4004(e)(1) of the Supplemental"),
    ("pl-118-34", "s1:toc(s101)", "Sec. 101."),
    ("pl-118-34", "tI/s101/c/2", "(2)then reduce by 56 percent"),
])
def test_find(name, path, begins):
    hit = find(article(name), path)
    assert hit is not None and " ".join(hit.replace("  ", " ").split()).startswith(begins)


def amend(body: str):
    """The operations read from a section whose text is `body`."""
    law = etree.fromstring(
        '<pLaw xmlns="http://schemas.gpo.gov/xml/uslm"><meta/><main><section><num value="1">SEC. 1. </num>'
        f"<content>{body}</content></section></main></pLaw>")
    art, _ = from_uslm.convert(law, "/us/pl/118/999")
    before = "".join(art.itertext())
    instructions.annotate(art)
    assert "".join(art.itertext()) == before
    return [e for e in art.iter(H + "span") if e.get("data-law") == "op"]


STRIKE = '<amendingAction type="delete">striking</amendingAction>'
INSERT = '<amendingAction type="insert">inserting</amendingAction>'


def test_replace_in_a_sentence():
    (op,) = amend(f'<ref href="/us/usc/t42/s1395x/s">Section 1861(s) of the Social Security Act (42 U.S.C. 1395x(s))</ref> is '
                  f'amended in the second sentence of paragraph (2)(A) by {STRIKE} “<quotedText>and</quotedText>” each place it '
                  f'appears and {INSERT} “<quotedText>or</quotedText>”.')
    assert op.get("data-op") == "replace" and op.get("data-count") == "all"
    assert op.get("data-target") == "/us/usc/t42/s1395x/s/2/A:sentence(2)"
    assert [q.get("data-law") for q in op.iter(H + "q")] == ["old", "new"]


def test_a_note_citation_is_not_the_section_amended():
    (op,) = amend(f'Subsection (b)(3) of section 4007 of the Supplemental Appropriations Act, 2008 (<ref href="/us/pl/110/252">Public '
                  f'Law 110–252</ref>; <ref href="/us/usc/t26/s3304">26 U.S.C. 3304 note</ref>) is amended by {STRIKE} '
                  f'“<quotedText>July</quotedText>” and {INSERT} “<quotedText>June</quotedText>”.')
    assert op.get("data-target") == "/us/pl/110/252/s4007/b/3"


def test_an_act_cited_by_its_first_section_gives_no_target():
    (op,) = amend(f'Section 5 of the Example Act (<ref href="/us/usc/t42/s241/etseq">42 U.S.C. 241 et seq.</ref>) is amended by '
                  f'{STRIKE} “<quotedText>July</quotedText>”.')
    assert op.get("data-target") is None
