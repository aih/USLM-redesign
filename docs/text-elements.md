# `chapeau`, `content` and `continuation`

USLM puts the text of a level in one of three elements. The User Guide defines [`chapeau`](https://usc-cdn.house.gov/download/resources/USLM-User-Guide.pdf) as “introductory text that comes before lower levels” and `continuation` as “final or interstitial text that comes after or between lower levels in a level hierarchy”. `content` holds the text of a level that has no lower levels.

**Finding.** The three elements are not needed. The position of the text gives the name in 751,120 of 751,345 blocks. The law has words for these places, and a path can name each one from the structure. USLM-H writes the text as `p`.

The counts are from [`analysis/text_elements.py`](../analysis/text_elements.py), over the 22 files listed in [citation-analysis.md](citation-analysis.md), and leave out notes. The full results are in [`text-elements.json`](../analysis/results/text-elements.json).

## Where text stands

| Position in the level | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| Alone: no lower level | 234,195 | 140,550 | 197,396 | 47,605 |
| Before the first lower level | 36,673 | 31,447 | 44,983 | 9,218 |
| Between two lower levels | 161 | 34 | 387 | 36 |
| After the last lower level | 2,608 | 483 | 5,190 | 379 |
| **Blocks named otherwise than by position** | 224 | 0 | 1 | 0 |

The 224 in the scanned volumes are 111 `chapeau` with no lower level after it, 105 `chapeau` between levels, and 8 `continuation` before a level or alone. The names record how a file was tagged there, and the words of the law do not differ.

Title 16 is in the corpus in USLM 1 and in USLM 2. Of 34,126 blocks with the same words, 5 have different names in the two files: 16 U.S.C. 397(a), 410hh–4(d), 460u–3, 824a–3(h)(2)(B) and 839b(h)(12)(B).

## What the names leave out

The three names suggest three functions: a lead-in, a complete provision, and the end of a sentence. The text does not divide that way.

**Text before a list.** Most of it is a lead-in that the list completes. Some of it is one or more complete sentences with a lead-in at the end, and some has no lead-in.

| Text before the first lower level | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| A lead-in alone: “The Secretary shall—” | 34,334 | 30,529 | 42,987 | 8,554 |
| Complete sentences, then a lead-in | 2,126 | 849 | 1,948 | 653 |
| Complete sentences only | 213 | 69 | 48 | 11 |

16 U.S.C. 45f(c)(7) is of the second kind. An instruction that amends “the first sentence of the matter preceding subparagraph (A)” reaches part of a `chapeau`.

**Text after a list.** Half of it finishes the sentence the lead-in began, and half is a new sentence.

| Text between or after lower levels | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| Begins with a small letter: “shall be punished as provided in subsection (c)” | 1,300 | 203 | 2,727 | 167 |
| Begins with a capital: “Such report shall be submitted before …” | 1,461 | 314 | 2,850 | 247 |

18 U.S.C. 1030(a) is of the first kind: paragraph (1) has no predicate without the text after paragraph (7). 16 U.S.C. 45f(c) is of the second. Both are `continuation`. The first letter tells them apart, and the element does not.

**Text alone.** 4,436 `content` elements have more than one paragraph inside, so an undesignated paragraph needs a further element (`p`) to be cited. 686 end like a lead-in, with a dash or colon and no level after it.

## What a citation needs

| Language | Scanned | Converted | Code | Answered by |
|---|--:|--:|--:|---|
| “the matter preceding paragraph (1)” | 251 | 661 | 16 | `:lead` |
| “the matter following paragraph (2)” | 51 | 83 | 20 | `:after(2)` |
| “the flush matter”, “the flush sentence” | 45 | 53 | 10 | `:tail` |
| “the undesignated matter”, “the undesignated paragraph” | 123 | 49 | 1 | `:p(n)` |
| “the first sentence” | 3,775 | 680 | 546 | `:sentence(n)`, in any of them |
| “the introductory matter” | 6 | 0 | 0 | `:lead` |
| “the chapeau” | 0 | 0 | 0 | |

- The law locates this text by the numbered provision beside it. A level can have text after paragraph (2) and more after paragraph (4); two `continuation` elements have the same name, and `:after(2)` and `:after(4)` are different places.
- No law or Code title in the corpus uses the word “chapeau”.
- `uslmh/find.py` computes the steps from the order of the children. For amendments of 2010 to 2023 that target them, the step finds text in the present Code for 200 of 214 `:lead` targets and 21 of 27 `:after(n)` targets whose provision is still there.

## What reading a provision needs

A program that shows one paragraph has to add the words it is read with. 392,789 of 588,957 lowest-level provisions stand under a level with text before or after them.

The rule uses position alone: take the text before the first lower level of each level above, the provision, and the text after the last lower level of each level above. `python -m uslmh read examples/usc-t18-s1030.xhtml s1030/a/2/B` prints:

```
(a) Whoever—
(2) intentionally accesses a computer without authorization or exceeds authorized access, and thereby obtains—
(B) information from any department or agency of the United States; or
shall be punished as provided in subsection (c) of this section.
```

## What an amendment does to the names

When an Act puts the first paragraph into a level that had none, the text already there changes from `content` to `chapeau`, though the Act does not amend it. When an Act strikes the last remaining paragraph, `chapeau` changes back to `content`. The corpus has 504 instructions of the form *inserting “(1)” before “The Secretary”*, which split a level's text and make it a lower level.

With `p`, the element changes only where the words do.

## Alternatives

| | Citation | Amendment | Reading one provision | Display | USLM 2 conversion |
|---|---|---|---|---|---|
| **`p`, named by position** | every place has a path | no renaming | by rule, from position | the first `p` runs in after the number | names restored by position: 751,120 of 751,345 |
| Keep the three elements | a path is still needed for two continuations | text renamed when a list comes or goes | the same rule | the same | exact |
| One element, `uslm-text`, with `p` inside it | the same as `p` | no renaming | the same rule | an extra wrapper on every block | by position |
| An element around the list (`uslm-list`) | the list has no name in citations, and two lists in one level need two elements | inserting text inside a list splits it | the same rule | indentation could follow it | removed |
| An attribute for function (`data-role="lead-in"`) | no use | an editor must keep it correct | could separate a predicate from a new sentence | none | dropped |

The three tags take 18.6 MB of the 510 MB of sections in the corpus.

A lead-in that the list completes and a closing phrase that needs the list are real distinctions. Punctuation and the first letter show them, and `uslmh` does not store them. If a use appears that the text cannot answer, the attribute in the last row can be added without changing the structure.

## Recommendation

1. Remove `chapeau`, `content`, `continuation` and `text`.
2. Write each undesignated block as `p`, a child of its level, in printed order.
3. Name the places by path: `:lead`, `:after(n)`, `:tail`, `:p(n)`, `:sentence(n)`.
4. Restore the USLM names by position when writing USLM.
