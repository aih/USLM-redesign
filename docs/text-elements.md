# `chapeau`, `content` and `continuation`

USLM puts the text of a level in one of three elements. The User Guide defines [`chapeau`](https://usc-cdn.house.gov/download/resources/USLM-User-Guide.pdf) as “introductory text that comes before lower levels” and `continuation` as “final or interstitial text that comes after or between lower levels in a level hierarchy”. `content` holds the text of a level that has no lower levels.

**Finding.** The three elements are not needed, and `p` can replace all of them. The position of the text gives the name in 751,120 of 751,345 blocks. The other 225 blocks read the same as `p`, once 100 of them are marked as the headings they are. The law has words for these places, and a path can name each one from the structure.

**Changed since the first version of this page.** Lines such as “Fiscal year 1998:” are headings, and are now written as headings. Position alone does not say which list a block between two lists belongs to; the reading rule now uses its punctuation as well. The page also covers the display and accessibility of `p`.

The counts are from [`analysis/text_elements.py`](../analysis/text_elements.py), over the 22 files listed in [citation-analysis.md](citation-analysis.md), and leave out notes. The full results are in [`text-elements.json`](../analysis/results/text-elements.json).

## Where text stands

| Position in the level | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| Alone: no lower level | 234,195 | 140,550 | 197,396 | 47,605 |
| Before the first lower level | 36,673 | 31,447 | 44,983 | 9,218 |
| Between two lower levels | 161 | 34 | 387 | 36 |
| After the last lower level | 2,608 | 483 | 5,190 | 379 |
| **Blocks named otherwise than by position** | 224 | 0 | 1 | 0 |

[The next section](#the-225-blocks-with-another-name) describes the last row.

Title 16 is in the corpus in USLM 1 and in USLM 2. Of 34,126 blocks with the same words, 5 have different names in the two files: 16 U.S.C. 397(a), 410hh–4(d), 460u–3, 824a–3(h)(2)(B) and 839b(h)(12)(B).

## The 225 blocks with another name

In these blocks the element is one that its position does not call for: a `chapeau` with no list after it, for example. All but one are in the volumes a vendor marked up from page images.

| Element and position | Blocks | Example | With `p` |
|---|--:|---|---|
| `chapeau`, no level below; ordinary text | 93 | “For an additional amount for ‘Salaries and expenses’, $63,000.” (104 Stat. 217) | the same as any other text |
| `chapeau`, no level below; ends with a dash or colon | 18 | “Section 5547 of title 5, United States Code, is amended by adding at the end the following:” (104 Stat. 1468) | the same as any other text. The list or quotation it leads to is elsewhere in the file, and `p` does not repair that |
| `chapeau` between lists; a fiscal year | 100 | “Fiscal year 1998:” (H. Con. Res. 178, 110 Stat. 4438) | a heading in a `uslm-level` |
| `chapeau` between lists; other text | 5 | “shall be considered to be a blind or disabled individual receiving supplemental security income benefits for so long as …” (94 Stat. 445) | `p`, read by the rule below |
| `continuation` before the first list | 7 | “but does not apply to—” (104 Stat. 1443); “schedule a” (15 U.S.C. 77aa) | `p`; the schedule is a heading |
| `continuation`, no level below | 2 | “after subparagraph (C) and redesignating the succeeding subparagraphs accordingly.” (104 Stat. 2574) | the same as any other text |

29 of the 111 `chapeau` with no level below are the text of an account in an appropriations act. `p` alone handles all of these except the headings: the 100 fiscal years and “schedule a”. Those need a heading element, and `chapeau` and `continuation` did not mark them as headings either.

## Text between two lists

618 blocks stand between lower levels. In USLM-H each is a `p` between the lists, except the headings.

```html
<uslm-paragraph id="s3132/a/2">
  <uslm-num>(2)</uslm-num>
  <p>“Senior Executive Service position” means any position … in which an employee—</p>
  <uslm-subparagraph id="s3132/a/2/A">…</uslm-subparagraph>
  …
  <p>but does not include—</p>
  <uslm-clause id="s3132/a/2/i">…</uslm-clause>
</uslm-paragraph>
```

| What the text does | Blocks | Example |
|---|--:|---|
| It is a heading, and the numbers begin again under it | 100 | “Fiscal year 1998:” |
| It leads into the next list, in the same sentence | 112 | “and thereafter performs or attempts to perform—” (18 U.S.C. 1952(a)) |
| It leads into the next list, as a new sentence | 75 | “For purposes of the preceding sentence, gross income means—” (42 U.S.C. 411(a)) |
| It ends the sentence of the list above | 146 | “the Secretary may, after providing the holder of the application an opportunity for an informal hearing, withdraw …” (110 Stat. 1321–315) |
| It is a new sentence after the list above | 185 | “The Commissioner shall also conduct periodic onsite reviews …” (42 U.S.C. 405(j)(6)) |

USLM calls 513 of the 618 `continuation` and 105 `chapeau`. The name does not tell these five uses apart. The last character and the first letter do: a dash or colon at the end leads into the next list, and a small letter at the start goes on with a sentence.

### Headings over lists

When lists under one level begin again at the same number, and the line before each has the same words but for a figure or a letter, each line is a heading. The converter writes an unnumbered level:

```html
<uslm-paragraph id="s104/1">
  <uslm-num>(1)</uslm-num> <p>National Defense (050):</p>
  <uslm-level id="s104/1:under(fiscal-year-1997)">
    <h5>Fiscal year 1997:</h5>
    <uslm-subparagraph id="s104/1:under(fiscal-year-1997)/A">…</uslm-subparagraph>
  </uslm-level>
  <uslm-level id="s104/1:under(fiscal-year-1998)">…</uslm-level>
</uslm-paragraph>
```

Before, subparagraph (A) for 1998 had the id `s104/1/A~2`. GPO's own markup of the 2017 budget resolutions has the same structure, a `level` with a `heading`. [appropriations.md](appropriations.md) covers budget resolutions and appropriations acts.

15 U.S.C. 77aa has two lists, headed “schedule a” and “schedule b”, each numbered from (1). Its paragraph (3) of schedule B is now `s77aa:under(schedule-b)/3`.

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

The rule uses position and punctuation:

1. The first text of a level leads into its first list. A later text that ends with a dash or colon leads into the list after it. Any other text belongs to the list above it.
2. A provision is read with the number, the heading and the lead-in of each level above it. The lead-in is that of its own list.
3. A lead-in that begins with a small letter goes on with the sentence before it, so the earlier lead-in is read as well.
4. After the provision comes the text that belongs to its list, and any later text that goes on with the same sentence.

The first version of this rule took the text before the first list and the text after the last one. That gave the wrong lead-in under 187 blocks that lead into a later list and under the 100 fiscal years: the 1998 figure for National Defense was printed under “Fiscal year 1997:”.

`python -m uslmh read examples/usc-t5-s3132.xhtml s3132/a/2/i` prints:

```
§ 3132. Definitions and exclusions
(a) For the purpose of this subchapter—
(2) “Senior Executive Service position” means any position in an agency … and in which an employee— but does not include—
(i) any position in the Foreign Service of the United States;
```

`read` on `s104/1:under(fiscal-year-1998)/A` of the budget resolution prints:

```
SEC. 104. MAJOR FUNCTIONAL CATEGORIES. The Congress determines and declares that the appropriate levels … are:
(1) National Defense (050):
Fiscal year 1998:
(A) New budget authority, $268,198,000,000.
```

The rule has limits. It prints a second lead-in after an item of the first list without the second list. Text after item (2) that speaks of the whole list is not printed with item (3). A lead-in that ends in a word or a comma is read as belonging to the list above.

## What an amendment does to the names

When an Act puts the first paragraph into a level that had none, the text already there changes from `content` to `chapeau`, though the Act does not amend it. When an Act strikes the last remaining paragraph, `chapeau` changes back to `content`. The corpus has 504 instructions of the form *inserting “(1)” before “The Secretary”*, which split a level's text and make it a lower level.

With `p`, the element changes only where the words do.

## `p` in HTML

**Display.** A browser shows `p` as a block, and a style sheet can change that. “(1) National Defense (050):” prints on one line because the number floats beside the paragraph. With no style sheet the number and the text stand on separate lines.

**Content.** A `p` [holds phrasing content](https://html.spec.whatwg.org/multipage/grouping-content.html), so a quotation of provisions, a list or a table cannot be inside it. An HTML parser ends the `p` where one begins. The HTML standard's own example writes a sentence with a list inside it as separate paragraphs. USLM-H does the same, and marks the rest of the sentence `<p data-cont="">`.

**Accessibility.** A `p` has the role [`paragraph`](https://www.w3.org/WAI/ARIA/apg/practices/structural-roles) with no further markup. A custom element is [`generic`](https://www.w3.org/TR/2026/REC-html-aria-20260415/): it has no role, and a label on it is not allowed unless a role is added.

- The style sheets of this draft set the first `p` after a number to `display: inline`. In Chromium 159 a `p` displayed that way loses the role `paragraph`: in `examples/usc-t18-s1030.xhtml`, 96 of 214 did. The style sheets now float the number, and all 214 keep it. `role="paragraph"` on the element also keeps it, and would have to be written on each one.
- In `css/statutes.css` a `p` after a run-in heading is still inline and has no role: 24 of 102 in `examples/pl-111-144.xhtml`.
- A sentence that a quotation interrupts is two paragraphs to a screen reader. `data-cont` is not exposed to one.
- The levels have no role, whether the text in them is `p` or another element. A listener hears the printed numbers and the headings. `role="group"` with a label such as “paragraph (1), subparagraph (A)” is possible.

The roles were read from Chromium's accessibility tree. No screen reader and no other browser has been tested.

## Alternatives

| | Citation | Amendment | Reading one provision | Display | USLM 2 conversion |
|---|---|---|---|---|---|
| **`p`, named by position** | every place has a path | no renaming | by rule, from position and punctuation | the first `p` runs in after the number | names restored by position: 751,120 of 751,345 |
| Keep the three elements | a path is still needed for two continuations | text renamed when a list comes or goes | the same rule | the same | exact |
| One element, `uslm-text`, in place of `p` | the same as `p` | no renaming | the same rule | can hold a quotation inside a sentence; has no paragraph role | by position |
| `uslm-text` with `p` inside it | the same as `p` | no renaming | the same rule | an extra wrapper on every block | by position |
| An element around the list (`uslm-list`) | the list has no name in citations, and two lists in one level need two elements | inserting text inside a list splits it | the same rule | indentation could follow it | removed |
| An attribute for function (`data-role="lead-in"`) | no use | an editor must keep it correct | could separate a predicate from a new sentence | none | dropped |

The three tags take 18.6 MB of about 500 MB of sections in the corpus.

A lead-in that the list completes and a closing phrase that needs the list are real distinctions. Punctuation and the first letter show them, and `uslmh` does not store them. If a use appears that the text cannot answer, the attribute in the last row can be added without changing the structure.

## Recommendations

1. Remove `chapeau`, `content`, `continuation` and `text`.
2. Write each undesignated block as `p`, a child of its level, in printed order.
3. Write a line that heads one of several lists as a heading in an unnumbered `uslm-level`, with `:under(…)` in its path.
4. Name the other places by path: `:lead`, `:after(n)`, `:tail`, `:p(n)`, `:sentence(n)`.
5. Read a provision with the lead-in of its own list, by the rule above.
6. Keep `p` over a custom text element. Mark the rest of an interrupted sentence with `data-cont`.
7. In a style sheet, keep `p` a block and float the number.
8. Leave levels without a role until labels on them have been tried with people who use screen readers.
9. Restore the USLM names by position when writing USLM.
