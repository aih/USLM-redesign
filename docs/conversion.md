# Conversion from and to USLM

`uslmh/` is a reference converter, written to test the design. It reads USLM 1 and USLM 2 and writes USLM 2 elements.

```
python -m uslmh convert usc16.xml --level /us/usc/t16/s45f -o s45f.xhtml
python -m uslmh back s45f.xhtml -o s45f.xml
python -m uslmh check s45f.xhtml
python -m uslmh find s45f.xhtml s45f/c/5
```

## Test

`analysis/round_trip.py` converts every section in the corpus to USLM-H and back, and compares the two USLM trees: each level's kind, number, heading and text; references and their targets; terms, provisos, quotations, amending verbs, dates, footnotes, marginal notes, page marks, source credits, notes and table cells.

| | Sections | The same | Size against USLM |
|---|--:|--:|--:|
| Statutes at Large, scanned | 42,152 | 41,573 (98.6%) | −21% |
| Statutes at Large, converted | 14,745 | 14,641 (99.3%) | −41% |
| Code, USLM 1 | 15,908 | 15,764 (99.1%) | −27% |
| Code, USLM 2 | 6,417 | 6,398 (99.7%) | −33% |
| All | 79,222 | 78,376 (98.9%) | −29% |

79,221 of the 79,222 are valid against `schema/uslm-h.rng`. The comparison leaves out white space and what the next section lists. The front matter of a whole law is compared for the three laws in `examples/` only.

`analysis/contents_round_trip.py` does the same for all 4,158 `toc` elements, the ones at the head of a chapter or title included. All of them return the same words in the same order.

The 846 sections that differ:

| Part | Sections |
|---|--:|
| Levels: in the scanned volumes, text named otherwise than by its position; in the Code, bracketed editor’s text that USLM puts outside the text elements | 415 |
| Quotations | 255 |
| Page marks | 156 |
| References | 25 |
| Tables of contents, marginal notes, verbs, notes | 29 |

A section can be in more than one row.

`check` also reports 207 ids whose last step is not the printed number. These come from `num/@value` differing from the number in the source.

## What a conversion from USLM drops

- `@class`, `@style` and every layout attribute.
- GUIDs in `@id`, unless `--guids` is given. It keeps those of the levels as `data-guid`, and conversion back restores them.
- The kind of an unnamed wrapper (`block`, `inline`).
- The verb “is amended” as an `amendingAction`; the words stay.
- `centerRunningHead` and the other running heads.
- `processedBy`, `publisher`, `rights` and similar metadata; `document()` accepts them as `meta`.

## What a conversion from USLM adds

- `release`, from `docPublicationName`. `uslmh stamp` adds `since` and `was` from an earlier release.
- The `id` of each level from its printed number.
- The nesting of a flat table of contents, from the order of its entries, and a link from each entry to its level.
- The word `:note` on a reference whose text says “note”.
- Operations, by rule, from the verbs USLM marks. In the 2010 to 2023 volumes there are 24,648, of which 15,087 (61%) get a target. The scanned volumes and the Code mark no verbs and get none.

A target read by rule needs review before it is used to change a law. [citation-analysis.md](citation-analysis.md) has the check against the Code.

The converter keeps the extent of each reference as the source has it. It does not mark parallel citations or add references the source lacks.

## What a conversion to USLM restores

- `chapeau`, `content` and `continuation`, from position.
- `num/@value` and `@identifier`, from the path.
- `amendingAction` around the verbs of an operation. Its target and roles have no USLM markup and are lost.
