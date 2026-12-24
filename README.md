# USLM-redesign

A draft of United States Legislative Markup in XHTML, for Acts of Congress and the United States Code. The working name is USLM-H, version 0.2.

- Each part of a law is a custom element with one prefix for Acts and the Code: `<uslm-chapter>`, `<uslm-section>`, `<uslm-clause>`. HTML elements are used for paragraphs, headings, links, quotations, tables and lists.
- The `id` of a level is its citation: section 4(a)(2)(B) is `id="s4/a/2/B"`.
- Text before, in and after a list is `p`. `chapeau`, `content` and `continuation` are removed.
- Text under a heading with no number, in appropriations acts and budget resolutions, is a level named by the heading: `tIII:under(federal-judicial-center)`.
- Amending instructions are operations, with a target, the words struck and the words inserted.
- A table of contents is a nested list of links.
- `since` on a level is the release its wording dates from. A version is a path and a release: `/us/usc/t16/s2206@119-121`.
- Layout is in style sheets.

## Contents

| | |
|---|---|
| [docs/spec.md](docs/spec.md) | the format |
| [docs/citation-analysis.md](docs/citation-analysis.md) | how statutes cite and amend, with counts, and what the format has for each kind of language |
| [docs/text-elements.md](docs/text-elements.md) | `chapeau`, `content` and `continuation`: what they hold, whether they are needed, and `p` in their place |
| [docs/appropriations.md](docs/appropriations.md) | appropriations acts and budget resolutions |
| [docs/tables-of-contents.md](docs/tables-of-contents.md) | the tables of contents in Acts and the Code, and one structure for them |
| [docs/versions.md](docs/versions.md) | versions of a provision, and what USLM's GUIDs mark |
| [docs/uslm-removals.md](docs/uslm-removals.md) | the markup removed from USLM |
| [docs/uslm-elements.md](docs/uslm-elements.md) | each of the 249 USLM 2.1.0 elements and its replacement |
| [docs/conversion.md](docs/conversion.md) | conversion to and from USLM, and its losses |
| [docs/rationale.md](docs/rationale.md) | reasons for the choices |
| [schema/](schema) | RELAX NG, compact and XML syntax |
| [css/](css) | style sheets for the Code and for statutes |
| [examples/](examples) | ten converted documents, each with its USLM source |
| [uslmh/](uslmh) | reference converter, checker and path finder |
| [analysis/](analysis) | the measurements and their results |

## Commands

Python 3.11 or later, with `lxml` and `pytest`.

```
python -m pytest
python -m uslmh check examples/*.xhtml
python -m uslmh find examples/usc-t16-s45f.xhtml s45f/c/5
python -m uslmh read examples/usc-t18-s1030.xhtml s1030/a/2/B
python -m uslmh stamp NEW.xhtml --previous OLD.xhtml -o OUT.xhtml
python -m uslmh version OUT.xhtml s2206@119-99
bash analysis/fetch.sh              # the corpus, into data/
python analysis/round_trip.py       # analysis/results/round-trip.json
```

`schema/uslm-h.rng` is generated from `schema/uslm-h.rnc` with [Trang](https://relaxng.org/jclark/trang.html).

Statutory text in `examples/` is from the United States Government Publishing Office and the Office of the Law Revision Counsel.
