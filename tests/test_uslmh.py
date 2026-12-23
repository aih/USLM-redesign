"""Run with `python -m pytest`. Reads the committed examples and needs no download."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from uslmh import check, compare, from_uslm, ids, instructions, to_uslm, versions  # noqa: E402
from uslmh.find import find, read  # noqa: E402
from uslmh.names import H, U, law  # noqa: E402

EXAMPLES = sorted((ROOT / "examples").glob("*.xhtml"))
SCHEMA = etree.RelaxNG(etree.parse(str(ROOT / "schema" / "uslm-h.rng")))


def doc(name: str):
    return next(etree.parse(str(ROOT / "examples" / f"{name}.xhtml")).iter(U + "doc"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_example_is_valid(path):
    root = etree.parse(str(path)).getroot()
    assert SCHEMA.validate(root), SCHEMA.error_log
    assert check.check(root) == []


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_example_returns_to_uslm(path):
    source = etree.parse(str(path.with_name(path.stem + ".uslm.xml"))).getroot()
    back = to_uslm.document(next(etree.parse(str(path)).iter(U + "doc")))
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
    ("usc-t16-s45f", "/us/usc/t16/s45f/c/5", "(5) If any individual tract"),
    ("usc-t16-s45f", "s45f/c/2:sentence(last)", "Except for so much of the property"),
    ("usc-t18-s1030", "s1030/a:tail", "shall be punished as provided in subsection (c)"),
    ("usc-t18-s1030", "s1030:term(protected-computer)", "(2) the term “protected computer” means a computer"),
    ("pl-111-144", "s2/b:lead", "Section 4004(e)(1) of the Supplemental"),
    ("pl-118-34", "s1:toc(s101)", "Sec. 101."),
    ("pl-118-34", "s1:toc(tII)", "TITLE II—"),
    ("pl-118-34", "tI/s101/c/2", "(2) then reduce by 56 percent"),
])
def test_find(name, path, begins):
    hit = find(doc(name), path)
    assert hit is not None and " ".join(hit.replace("  ", " ").split()).startswith(begins)


def test_read_joins_the_lead_in_and_the_closing_text():
    lines = read(doc("usc-t18-s1030"), "s1030/a/1")
    assert "Whoever—" in lines[0]
    assert lines[1].startswith("(1)")
    assert lines[-1] == "shall be punished as provided in subsection (c) of this section."


def test_contents_nest_as_the_levels_do():
    toc = next(doc("pl-118-34").iter(U + "toc"))
    kinds = [(li.get("data-kind"), sum(a.tag == H + "ol" for a in li.iterancestors())) for li in toc.iter(H + "li")]
    assert kinds[:3] == [("section", 1), ("title", 1), ("section", 2)]
    assert toc.find(f".//{H}a").get("href") == "#s1"


def amend(body: str):
    """The operations read from a section whose text is `body`."""
    act = etree.fromstring(
        '<pLaw xmlns="http://schemas.gpo.gov/xml/uslm"><meta/><main><section><num value="1">SEC. 1. </num>'
        f"<content>{body}</content></section></main></pLaw>")
    art, _ = from_uslm.convert(act, "/us/pl/118/999")
    before = "".join(art.itertext())
    instructions.annotate(art)
    assert "".join(art.itertext()) == before
    return list(art.iter(U + "op"))


STRIKE = '<amendingAction type="delete">striking</amendingAction>'
INSERT = '<amendingAction type="insert">inserting</amendingAction>'


def test_replace_in_a_sentence():
    (op,) = amend(f'<ref href="/us/usc/t42/s1395x/s">Section 1861(s) of the Social Security Act (42 U.S.C. 1395x(s))</ref> is '
                  f'amended in the second sentence of paragraph (2)(A) by {STRIKE} “<quotedText>and</quotedText>” each place it '
                  f'appears and {INSERT} “<quotedText>or</quotedText>”.')
    assert op.get("type") == "replace" and op.get("count") == "all"
    assert op.get("target") == "/us/usc/t42/s1395x/s/2/A:sentence(2)"
    assert [law(q.getparent()) for q in op.iter(H + "q")] == ["old", "new"]


def test_a_note_citation_is_not_the_section_amended():
    (op,) = amend(f'Subsection (b)(3) of section 4007 of the Supplemental Appropriations Act, 2008 (<ref href="/us/pl/110/252">Public '
                  f'Law 110–252</ref>; <ref href="/us/usc/t26/s3304">26 U.S.C. 3304 note</ref>) is amended by {STRIKE} '
                  f'“<quotedText>July</quotedText>” and {INSERT} “<quotedText>June</quotedText>”.')
    assert op.get("target") == "/us/pl/110/252/s4007/b/3"


def test_an_act_cited_by_its_first_section_gives_no_target():
    (op,) = amend(f'Section 5 of the Example Act (<ref href="/us/usc/t42/s241/etseq">42 U.S.C. 241 et seq.</ref>) is amended by '
                  f'{STRIKE} “<quotedText>July</quotedText>”.')
    assert op.get("target") is None


# ---------------------------------------------------------------- versions

def release(label: str, body: str):
    return etree.fromstring(
        f'<uslm-doc xmlns="http://www.w3.org/1999/xhtml" type="code" path="/us/usc/t16" release="{label}">'
        f'<uslm-section id="s5"><h2><uslm-num>§ 5.</uslm-num> Parks</h2>{body}</uslm-section></uslm-doc>')


def sub(letter: str, words: str) -> str:
    return f'<uslm-subsection id="s5/{letter}"><uslm-num>({letter})</uslm-num><p>{words}</p></uslm-subsection>'


def test_since_marks_the_level_that_changed_and_no_other():
    a = release("119-99", sub("a", "One.") + sub("b", "Two."))
    b = release("119-121", sub("a", "One.") + sub("b", "Two, as amended."))
    c = release("119-154", sub("a", "One.") + sub("b", "Two, as amended."))
    versions.stamp(a)
    assert versions.stamp(b, a)["changed"] == 1
    versions.stamp(c, b)
    assert [e.get("id") for e in c.iter() if e.get("since")] == ["s5/b"]
    assert versions.version(c, "s5/a") == "/us/usc/t16/s5/a@119-99"
    assert versions.version(c, "/us/usc/t16/s5/b") == "/us/usc/t16/s5/b@119-121"
    assert versions.version(c, "s5") == "/us/usc/t16/s5@119-121"
    assert versions.holds(c, "s5/a", "119-100") is True
    assert versions.holds(c, "s5/b", "119-100") is False
    assert versions.holds(c, "s5/b", "118-22") is None


def test_a_removed_level_changes_the_one_around_it_and_not_its_neighbor():
    a = release("119-99", sub("a", "One.") + sub("b", "Two."))
    b = release("119-121", sub("a", "One."))
    versions.stamp(a)
    assert versions.stamp(b, a)["removed"] == 1
    assert versions.version(b, "s5") == "/us/usc/t16/s5@119-121"
    assert versions.version(b, "s5/a") == "/us/usc/t16/s5/a@119-99"


def test_a_renumbered_level_names_the_path_it_had():
    a = release("119-99", sub("a", "One.") + sub("b", "Two."))
    b = release("119-121", sub("a", "One.") + sub("b", "New.") + sub("c", "Two."))
    versions.stamp(a)
    versions.stamp(b, a)
    assert {e.get("id"): e.get("was") for e in b.iter(U + "subsection")} == {"s5/a": None, "s5/b": None, "s5/c": "s5/b@119-99"}
    c = release("119-154", sub("a", "One.") + sub("b", "New.") + sub("d", "Two."))
    versions.stamp(c, b)
    assert next(e for e in c.iter() if e.get("id") == "s5/d").get("was") == "s5/c@119-121"


def test_release_points_sort_in_the_order_they_were_published():
    labels = ["113-21", "118-22", "118-22u1", "119-99", "119-102not101", "119-102"]
    assert sorted(reversed(labels), key=versions.order) == labels


def test_two_versions_of_a_section_can_stand_in_one_document():
    page = from_uslm.document(etree.fromstring(
        '<uslm-doc xmlns="http://www.w3.org/1999/xhtml" type="code" path="/us/usc/t5" release="119-154">'
        '<uslm-section id="s1" expires="2027-01-01"><p>Now.</p></uslm-section>'
        '<uslm-section id="s1@2027-01-01" effective="2027-01-01"><p>Then.</p></uslm-section></uslm-doc>'), "x")
    page = etree.fromstring(etree.tostring(page))
    assert SCHEMA.validate(page), SCHEMA.error_log


def test_guids_survive_when_asked_for():
    src = etree.fromstring('<section xmlns="http://schemas.gpo.gov/xml/uslm" identifier="/us/usc/t16/s5" id="id-1">'
                           '<num value="5">§ 5.</num><heading>Parks</heading><content>One.</content></section>')
    art, _ = from_uslm.convert(src, "/us/usc/t16", guids=True)
    assert art[0].get("data-guid") == "id-1"
    assert to_uslm.convert(art)[0].get("id") == "id-1"
    assert "data-guid" not in from_uslm.convert(src, "/us/usc/t16")[0][0].attrib
