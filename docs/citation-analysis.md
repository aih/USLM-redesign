# How statutes cite and amend, and what the files hold

The counts are from the scripts in [`analysis/`](../analysis), and the full results are in [`analysis/results/`](../analysis/results).

## Files read

| Group | Files | Size |
|---|---|--:|
| Statutes at Large, scanned and converted by a vendor | volumes 1, 26, 49, 64, 72, 80, 94, 104, 110, 116 | 218 MB |
| Statutes at Large, converted by GPO from typesetting files | volumes 124, 131, 136, 137 (2010 to 2023) | 112 MB |
| United States Code, USLM 1 | titles 5, 15, 18, 26, 42 through Public Law 119-154 | 232 MB |
| United States Code, USLM 2 | titles 1, 16, 49, from OLRC's sample | 53 MB |

The citation counts come from patterns applied to the text. They show proportions, and an individual count can be off by a few percent. The scanned volumes have OCR errors.

## References to other provisions

| | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| Citations of a designated provision | 158,536 | 99,205 | 134,722 | 22,368 |
| Innermost level first: “paragraph (1) of section 5” | 17,941 | 13,207 | 13,375 | 2,265 |
| Outermost level first: “section 5, paragraph (1)” | 675 | 157 | 1,511 | 221 |
| Several provisions: “paragraphs (1) and (3)” | 15,156 | 8,650 | 19,035 | 3,963 |
| A range: “sections 3 through 9” | 1,843 | 1,470 | 1,289 | 1,142 |
| “This section”, “this paragraph” | 38,010 | 18,846 | 49,029 | 9,883 |
| “This Act”, “this title”, “this chapter” | 45,546 | 17,346 | 47,883 | 11,619 |
| “Such section”, “said Act” | 11,133 | 6,008 | 5,830 | 793 |

About two thirds of citations name one level, and the longest name nine.

**Relative citations.** “Paragraph (1)” with nothing after it means the paragraph (1) nearest above the citation. Climbing the levels and matching the name and the designator finds the provision for 58,977 of 60,034 such citations in the USLM 1 titles (98.2%) and 8,513 of 8,640 in USLM 2 (98.5%). They need no markup.

**Existing references.** In the converted volumes 8,508 of 99,205 citations are inside a `ref`. In the USLM 1 titles 25,770 of 134,722 are. The USLM 2 samples have a `ref` in the text of the law for footnotes alone.

**Citations of notes.** 5,652 of the 29,598 Code references in the converted volumes print the word “note”, as in “26 U.S.C. 3304 note”: 4,120 in marginal notes, 1,380 in the text of the law and 152 in quoted text. The words mean a provision of another Act, printed in the Code as a note under section 3304. No `href` records the word: 5,451 are the path of the section, `/us/usc/t26/s3304`, and 201 are the path of a title or a smaller provision. The proposed path is `/us/usc/t26/s3304:note`. `analysis/results/note-references.json` has the counts and examples by volume.

## Parts with no designator

| Language | Amending text, scanned | Amending text, converted | Other text, scanned | Other text, converted |
|---|--:|--:|--:|--:|
| A sentence: “the second sentence” | 3,237 | 566 | 492 | 80 |
| Punctuation: “the period at the end” | 1,781 | 1,097 | 47 | 7 |
| Table of contents | 1,303 | 570 | 121 | 110 |
| Heading | 1,171 | 942 | 1,071 | 3,145 |
| “The item relating to section 101” | 1,024 | 563 | 21 | 12 |
| An undesignated paragraph by number | 363 | 49 | 208 | 48 |
| Proviso | 329 | 78 | 350 | 536 |
| “The matter preceding paragraph (1)” | 278 | 687 | 13 | 326 |
| “Under the heading …” | 161 | 77 | 538 | 1,115 |
| “The matter following paragraph (2)” | 79 | 95 | 35 | 14 |
| The section designation | 68 | 20 | 2 | 0 |
| Flush matter | 35 | 53 | 0 | 0 |
| A clause by number: “the last clause” | 15 | 1 | 5 | 1 |

USLM has a name for the text before and after a list, and attributes for a position (`@pos`, `@posText`, `@posCount`), which no file in the corpus uses.

## Amending language

| | Scanned | Converted |
|---|--:|--:|
| “is amended” | 26,081 | 11,711 |
| inserting | 23,070 | 15,873 |
| striking | 20,506 | 14,145 |
| “at the end” | 8,479 | 4,050 |
| adding | 7,212 | 3,798 |
| “amended to read as follows” | 4,403 | 1,039 |
| after or before quoted words | 4,085 | 2,306 |
| redesignating | 2,712 | 2,283 |
| through quoted words: “all that follows through” | 1,591 | 940 |
| “each place it appears” | 1,228 | 725 |
| “the second place it appears” | 291 | 39 |
| transferring or moving | 77 | 70 |

In the converted volumes the commonest shape is a deletion and an insertion of quoted words: 6,553 with the two verbs alone and 2,334 after “is amended”. Next is an added block, 1,799.

## From language to markup

| Language | Markup |
|---|---|
| “In section 4, paragraph (a) of the X Act” | `a[href="/us/pl/…/s4/a"]` around the whole phrase |
| “section 5(b)(1)(A)” | `/s5/b/1/A` |
| “title VI, part A” of an Act | `/tVI/ptA` |
| “in the last clause of paragraph (2)” | `/2/iii`, the last designated clause |
| “in the matter preceding paragraph (1)” | `:lead` |
| “in the flush matter following paragraph (4)” | `:after(4)` |
| “the second clause (iv) (relating to analysis)” | `/iv~2` |
| “the fourth undesignated paragraph under the heading ‘International Boundary …’” | `:under(international-boundary-…):p(4)` |
| “by striking ‘X’ and inserting ‘Y’” | `span[data-op=replace]` with `q[data-law=old]` and `q[data-law=new]` |
| “and inserting the following subclause” | `data-op="insert"` and `blockquote[data-law=new]` with the subclause marked as a level |
| “by redesignating paragraphs (2) and (3) as paragraphs (3) and (4)” | `data-op="redesignate"` with `a[data-law=old]` and `a[data-law=new]` |
| “each place it appears” | `data-count="all"` |
| “all that follows through ‘Z’” | `q[data-law=through]` |

A clause of a sentence that has no designator (“the last clause”) has no step of its own. The pattern finds 25 in the four groups.

## Checking targets against the Code

`analysis/instruction_targets.py` takes the operations of the 2010 to 2023 volumes whose target is in title 5, 15, 18, 26 or 42, and looks in the Code as it now stands.

| | |
|---|--:|
| Operations with a target in those titles | 5,400 |
| The section is in the Code | 5,364 (99.3%) |
| The whole path is in the Code | 5,039 (93.3%) |
| Replacements and insertions of 12 characters or more whose words are in the section | 1,272 |
| … in the target provision itself | 1,179 (92.7%) |

Later laws have moved or repealed some of the rest. Of 1,993 replacements and insertions of that length, 721 have words that are no longer in the section or were read against the wrong one; the script does not tell these apart. Of 114 targets in a public law that is itself in the four volumes, 106 name a section that law has.
