# USLM-redesign

A draft of United States Legislative Markup in XHTML, for Acts of Congress and the United States Code. The working name is USLM-H, version 0.1.

- Every level of a law is a `<section>`, with its kind in one attribute, `data-law`, and its citation path as its `id`: section 4(a)(2)(B) is `id="s4/a/2/B"`.
- Text before, in and after a list is `p`. `chapeau`, `content` and `continuation` are removed.
- Amending instructions are operations, with a target, the words struck and the words inserted.
- Layout is in style sheets.

## Contents

| | |
|---|---|
| [docs/spec.md](docs/spec.md) | the format |
| [docs/citation-analysis.md](docs/citation-analysis.md) | how statutes cite and amend, with counts |
| [docs/uslm-removals.md](docs/uslm-removals.md) | the markup removed from USLM |
| [docs/uslm-elements.md](docs/uslm-elements.md) | each of the 249 USLM 2.1.0 elements and its replacement |
| [docs/conversion.md](docs/conversion.md) | conversion to and from USLM, and its losses |
| [docs/rationale.md](docs/rationale.md) | reasons for the choices |
| [schema/](schema) | RELAX NG, compact and XML syntax |
| [css/](css) | style sheets for the Code and for statutes |
| [examples/](examples) | seven converted documents, each with its USLM source |
| [uslmh/](uslmh) | reference converter, checker and path finder |
| [analysis/](analysis) | the measurements and their results |

## Commands

Python 3.11 or later, with `lxml` and `pytest`.

```
python -m pytest
python -m uslmh check examples/*.xhtml
python -m uslmh find examples/usc-t16-s45f.xhtml s45f/c/5
bash analysis/fetch.sh              # the corpus, into data/
python analysis/round_trip.py       # analysis/results/round-trip.json
```

`schema/uslm-h.rng` is generated from `schema/uslm-h.rnc` with [Trang](https://relaxng.org/jclark/trang.html).

Statutory text in `examples/` is from the United States Government Publishing Office and the Office of the Law Revision Counsel.
