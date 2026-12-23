# Tables of contents

The corpus has 4,179 tables of contents in USLM. This page says where they stand, how USLM marks them, how far they agree with the text, and recommends one structure for all of them.

**Recommendation in brief.** One element, `uslm-toc`, holds a nested list that follows the hierarchy. Each entry has a kind, a printed number, a printed heading and a link. The printed words are kept for enacted tables, since they are law and can differ from the headings. The same entry serves a chapter table, an Act's table, a one-line amendment to either, and a volume's list of laws.

The counts are from [`analysis/tables_of_contents.py`](../analysis/tables_of_contents.py), with full results in [`tables-of-contents.json`](../analysis/results/tables-of-contents.json).

## Where tables stand

| | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| Tables | 1,970 | 947 | 1,003 | 259 |
| Entries | 84,663 | 16,226 | 17,340 | 6,817 |
| In a section of an Act (“SEC. 2. TABLE OF CONTENTS.”) | 252 | 170 | | |
| At the head of a title | 78 | 158 | 6 | 3 |
| At the head of a chapter | 105 | 0 | 556 | 246 |
| At the head of a subchapter | 0 | 0 | 162 | 0 |
| At the head of a part or subpart | 21 | 0 | 269 | 0 |
| At the head of a subtitle or an unnamed level | 16 | 0 | 10 | 10 |
| Quoted in an amendment | 1,440 | 611 | | |
| List or index of a volume | 58 | 7 | | |

One converted table is outside any section.

**Amendments are the commonest use in Acts.** Of 2,051 quoted tables, 1,567 have one entry: *inserting after the item relating to section 1983 the following new item*. 194 have six or more, most of them the table of a new chapter.

**Volume lists are a different document.** 62,786 of the 84,663 scanned entries are in 58 lists of laws and indexes, with a page for each entry.

## Kinds of table

| Kind | Entries | Printed beside the entry | Example |
|---|---|---|---|
| Sections of one chapter | one kind | | 15 U.S.C. ch. 1 |
| Sections grouped by subchapter and part | subchapters, parts, subparts and sections | | 42 U.S.C. ch. 6A |
| Chapters of a title or part | one or two kinds | the chapter's first section | 18 U.S.C. pt. I |
| An Act's sections, by title and subtitle | divisions, titles, subtitles and sections | | Pub. L. 118–34, § 1(b) |
| A table of another Act, printed in this one | any | | Pub. L. 111–148 |
| Entries to insert in an existing table | often one | | Pub. L. 111–203 |
| Articles of a treaty | articles, by title and chapter | | Universal Postal Convention |
| Laws, plans and treaties in a volume | laws | date and page | 64 Stat. |

In 1,231 entries the number beside the heading can be compared with the first section of the level named. 1,117 are the same.

## How USLM marks them

Four structures are in use for the same thing.

| Files | Table | Hierarchy | Link |
|---|---|---|---|
| Code, USLM 1 | `toc/layout` with `tocItem/column` rows, `role="twoColumnTOC"` or `threeColumnTOC` | flat; a `header` row names each subchapter or part, with a `role` such as `tocSubchapterHeader` | 15,723 of 17,340 entries |
| Code, USLM 2 | `toc` with `referenceItem`, and `groupItem` for subchapters | nested | none |
| Statutes at Large | `toc` with `referenceItem role="section"`, `role="title"` | flat | 27 of 100,889 entries |
| Volumes | `index`, or `toc` with a page `target` | flat | none |

- 598 tables outside amendments and volume lists name more than one kind of level. In 540 of them the markup is flat, so a program has to work out that section 101 is under title I.
- Converting the Code from USLM 1 to USLM 2 gained the nesting and lost the links.
- The kind of level is in the markup of 26% of scanned entries, 99% of converted ones, 9% in USLM 1 and 7% in USLM 2. In the Code it is in the column heading (“Sec.”, “Chap.”).
- `toc` also holds other lists. One in Public Law 117–328 is a schedule of percentages.

## Do the tables agree with the text?

Each table was compared with the levels it lists, in 1,970 tables that are not quoted and not volume lists.

| Entries | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| Compared | 16,830 | 14,925 | 17,291 | 6,817 |
| The same heading | 3,566 | 2,403 | 15,116 | 6,253 |
| The same words, other capitals or punctuation | 11,826 | 12,283 | 1,160 | 248 |
| Both say repealed, omitted or transferred, in other words | 0 | 0 | 590 | 186 |
| Other words | 568 | 106 | 143 | 53 |
| The entry is a range or list (“30 to 33. Repealed.”) | 10 | 0 | 264 | 68 |
| No such level in the text | 860 | 133 | 18 | 9 |

- 94.6% of entries repeat the heading, apart from capitals and punctuation. An Act prints “Airport improvement program.” in its table and “AIRPORT IMPROVEMENT PROGRAM.” over the section.
- 870 have other words. In title 5 the table has “552a. Records about individuals.” and the section is headed “Records maintained on individuals”. Title 5 is enacted as law, so both are the words of the statute. Some differences in the scanned volumes are OCR errors.
- The entries with no level come from a table of another Act printed inside this one, and from tagging. Public Law 111–148 prints a table for title XXVII of the Public Health Service Act, whose sections 2701 to 2705 have the numbers of other sections of the Act itself. A link by number alone reaches the wrong section there.
- In the Code, 1,658 levels have no entry of their own, and 1,651 of them are repealed, omitted or transferred levels covered by a range. The 7 in force include chapter 165 of title 42 and 16 U.S.C. 1870.
- An omnibus Act's table often stops at its divisions, so a level with no entry in an Act is not an error by itself.

## What citations and amendments need

- **One entry has an address.** “The item relating to section 101” occurs 1,587 times in amending language of the Acts, and “table of contents”, “table of sections” or “chapter analysis” 1,873 times. The path is `:toc(s101)` after the level that holds the table: `/us/usc/t49/ch481:toc(s48103)`.
- **An entry can stand alone** in an amendment, with no table around it in the printed law.
- **The printed words are kept.** An amendment strikes and inserts words in the entry itself, separately from the section's heading.
- **A group is an entry.** “TITLE I—” and “SUBCHAPTER II—” have entries under them and can be struck with them.

## Alternatives

| | Hierarchy | Enacted words | Amendment of one entry | Link | Display |
|---|---|---|---|---|---|
| **`uslm-toc` with nested `ol`** | nested | kept | an entry has a path | on each entry | a list without a style sheet |
| Flat rows with a kind on each (USLM 1, statutes) | worked out from the order | kept | an entry has a path | possible | needs a style sheet to indent |
| HTML `table` | worked out | kept | a row | possible | columns; reads as data to a screen reader |
| `nav` | nested | kept | the same | on each entry | a landmark; a quoted entry in an amendment is no navigation |
| Generate every table from the headings | nested | lost: 870 entries differ, and 4 to 5% of entries in the Code are ranges or notes of repeal | nothing to amend | exact | the same |

## Recommendation

**1. One element for every table.** `uslm-toc` replaces `toc`, `layout` used as a table of contents, `tocItem`, `referenceItem`, `groupItem`, `headingItem` and `index`.

```html
<uslm-toc origin="editorial">
  <uslm-toc-head><span>Sec.</span></uslm-toc-head>
  <ol>
    <li data-kind="section"><a href="#s1"><uslm-num>1.</uslm-num> Trusts, etc., in restraint of trade illegal; penalty.</a></li>
    <li data-kind="section" data-status="repealed" data-through="#s33"><a href="#s30"><uslm-num>30 to 33.</uslm-num> Repealed.</a></li>
  </ol>
</uslm-toc>
```

**2. Nest entries as the levels nest.** The kind of level is on each entry (`data-kind`), so a program does not read it from the column heading.

**3. Say where the table comes from.** `origin` is `enacted`, `editorial` or `generated`.

- `enacted`: an Act's own table, and the tables of a title enacted as positive law. The words are law. Keep them.
- `editorial`: a table the Office of the Law Revision Counsel wrote for a title that is not positive law. Keep the printed words, or generate the table.
- `generated`: made from the headings by a program. It need not be in the file.

**4. Link each entry to the level of its kind and number nearest the table.** A table of another Act names that Act in `of`, and its entries link there. An entry with no level in the file has a `span` in place of the link.

**5. Put what is printed beside an entry in `uslm-locator`.** A page or a chapter's first section. An entry can have more than one: a list of reorganization plans has a date and a page.

**6. Give ranges and dead entries attributes.** `data-through` for the last section of a range and `data-status` for repealed, omitted, transferred, renumbered, reserved and terminated.

**7. Use the same entries in amendments.** New entries are a `uslm-toc` inside `uslm-new`, with one entry or many. The target is `:toc(s101)` with a position (`pos="after"`), or `:toc` for a whole table.

**8. Make volume lists and indexes documents of their own**, with the same element.

**9. Check instead of assuming.** `python -m uslmh check` reports an entry whose link reaches a level of another kind or number. The comparison above can run on each release to report headings that differ.

## Test

[`analysis/contents_round_trip.py`](../analysis/contents_round_trip.py) writes every `toc` in the corpus in this form and back to USLM.

| | Scanned | Converted | Code 1.x | Code 2.x |
|---|--:|--:|--:|--:|
| `toc` elements | 1,949 | 947 | 1,003 | 259 |
| The same words in the same order | 1,949 | 947 | 1,003 | 259 |
| Valid against the schema | 1,949 | 947 | 1,003 | 259 |

The 21 `index` elements of the scanned volumes are not in this test.

The converter gives the depth from USLM's groups where the file has them, and from the order of the kinds where the list is flat. It sets `origin="editorial"` for titles of the Code that are not positive law, and does not set `of`: a table of another Act has to be marked by hand.
