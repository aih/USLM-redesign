# Reasons for the design

[spec.md](spec.md) describes the format. The measurements cited here are in [citation-analysis.md](citation-analysis.md).

## Custom elements

Version 0.1 wrote every level as `<section data-law="…">`. Version 0.2 uses an element for each concept of the law that HTML does not have. HTML keeps the ones it has: paragraphs, headings, links, quotations, tables, lists.

The [HTML standard](https://html.spec.whatwg.org/multipage/custom-elements.html) requires a hyphen in the name of a custom element. An element with such a name is valid without a script, and HTML will not define one of its own by the same name.

A custom element has no role for a screen reader. An HTML `section` without a label has none either, so the levels lose nothing by the change. Headings, links, tables and quotations are HTML's and keep their roles.

## One prefix

Three ways to name the elements were compared.

| | `<chapter>` | `<usc-chapter>`, `<act-chapter>` | `<uslm-chapter>` |
|---|---|---|---|
| Valid in HTML | no: an unknown element, with a name HTML could take later | yes | yes |
| The whole vocabulary can follow the rule | no: `title`, `section`, `article`, `header`, `label`, `meta` and `source` mean something else in HTML | yes | yes |
| A Code section quoted in an Act | the same element | which prefix applies: the document's, or the quoted law's | the same element |
| Style sheets, checkers, converters | one set | one set for each prefix | one set |
| A new kind of document | nothing to add | a new prefix for every level | a new value of `type` |

A second namespace (`<uslm:chapter>`) has no clash in XML. An HTML parser does not read namespaces, and gives an element whose name is the whole string `uslm:chapter`.

The levels of Acts and the Code are the same. All 16 kinds of level in the Code titles read occur in Acts too ([`level-kinds.json`](../analysis/results/level-kinds.json)):

| Level | Acts | Quoted in Acts | Code |
|---|--:|--:|--:|
| Chapter | 576 | 163 | 892 |
| Section | 59,010 | 7,849 | 22,325 |
| Subsection | 68,948 | 26,809 | 54,540 |
| Paragraph | 109,458 | 51,728 | 108,886 |
| Subparagraph | 56,135 | 43,237 | 91,038 |
| Clause | 16,165 | 21,897 | 47,669 |

A level of an Act becomes a level of the Code when it is codified or executed as an amendment, and keeps its element under one prefix. What does differ is in the kind of document: source credits and editorial notes in the Code, enacting clauses and marginal notes in Acts. Those have elements of their own, and `uslm-doc[type]` says which document it is. A profile of the schema for each `type` can forbid the others.

## An element for each level

The kind of level is the element's name, so a selector, a query and an editor's list of tags all show it. The content of every level is the same in the schema: a number, a heading, text, and levels. The schema does not fix which level can stand in which, because the law does not: section 101 can be in a title, a subtitle or a part, and a paragraph can be directly in a section.

`class` was not used for the legal kind because host pages, style frameworks and editors add and rename classes. [LegalHTML](https://2023.eswc-conferences.org/wp-content/uploads/2023/05/paper_Stellato_2023_LegalHTML.pdf) uses customized built-in elements (`is="lh-…"`), which need a script and which [Safari does not implement](https://caniuse.com/mdn-api_customelementregistry_builtin_element_support).

## No `chapeau`, `content`, `continuation`

Position gives the name in 751,120 of 751,345 text blocks, and the law speaks of “the matter preceding paragraph (1)”, never of a chapeau. [text-elements.md](text-elements.md) is the analysis, and also compares `p` with a custom element for text.

## Headings without a number

Appropriations acts and budget resolutions cite and group text by headings. The heading is the only name such text has, so it is part of the path. [appropriations.md](appropriations.md) is the analysis.

## Tables of contents

The four structures in the files become one nested list, with the printed words kept. [tables-of-contents.md](tables-of-contents.md) is the analysis.

## `id` as the citation

USLM gives a level up to four identifiers: `@id`, `@identifier`, `@temporalId` and `num/@value`. `num/@value` can be read from the printed number in 99.6% or more of cases in every group. `@id` is a GUID that changes each time a file is generated, and takes 6 to 17 MB in each group. [versions.md](versions.md) has the measurements and what marks a version in its place. `@temporalId` does not occur in the corpus.

HTML allows any character except white space in an `id`, so a slash is legal. A path as `id` makes the citation the link. A CSS selector for one needs escaping (`#s4\/a\/2`), or the attribute form `[id="s4/a/2"]`.

Sections are named without the title or division above them because the law cites them that way, and because their numbers run through the Act. 82 of 8,717 scanned laws and 11 of 686 converted ones use a section number twice; their sections have the full path.

## Operations

USLM's `amendingAction` marks the verb alone, 46,323 times in the converted volumes. A program has to work out which quotation each verb governs and which provision the words are struck from. The reading is stated once, in the file, by `uslm-op`.

Of the operations read by rule in the 2010 to 2023 volumes, about three in five have a target. The rest amend an Act that the file cites with no public law number or Code section, or in a way the rules do not read. A drafting tool knows the target when the text is written.

## Page breaks outside the text

USLM writes `137 STAT. 1113` as text inside a sentence. In USLM-H the label is an attribute, so the text of a paragraph is the words of the law. The style sheet shows it.

## Indentation

The Code in USLM 1 carries `indent0`, `indent1` and other classes on levels. Provisions at one depth carry different ones: at depth 1 in `derivable-style.json`, 35,685 have `indent1`, 32,600 `indent3` and 10,398 `indent0`. The USLM 2 files in the corpus have none on levels. The style sheets give one step for each level. An exact copy of a page's layout is outside the format; the PDF is the record of it.
