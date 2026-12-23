# Reasons for the design

[spec.md](spec.md) describes the format. The measurements cited here are in [citation-analysis.md](citation-analysis.md).

## Standard elements with `data-law`

Three ways to write USLM's vocabulary in HTML were compared.

| | USLM element names in the XHTML namespace | Custom elements (`<usc-chapter>`) | HTML elements with `data-law` |
|---|---|---|---|
| `title`, `section`, `article`, `header`, `label`, `meta`, `source`, `main`, `figure` | mean something else in HTML; `title` in `body` switches the HTML parser to text | free of clashes | HTML's own meaning |
| `chapter`, `paragraph`, `clause` | unknown elements, inline by default | valid | not needed |
| `p` with a table or a list inside | the HTML parser closes the `p` | same | the text is split, with `data-cont` |
| Screen readers, outline, reader mode, search engines | no roles | no roles unless added | headings, regions, links, tables, quotations |
| Editing with HTML tools | breaks | partial | works |

A second namespace inside XHTML has no clash, and loses the browser's behavior for headings, links and tables. It also cannot be served as `text/html`.

USLM elements that share a name with an HTML element: `meta`, `label`, `main`, `header`, `p`, `br`, `img`, `figure`, `figCaption`, `b`, `i`, `sub`, `sup`, `del`, `ins`, `span`, `title`, `article`, `section`, `source`. `table` is already HTML's in USLM.

`class` was not used for the legal kind because host pages, style frameworks and editors add and rename classes. `role` was not used because its values are fixed by ARIA; the USLM User Guide's HTML mapping, which writes the element name in `role`, produces invalid ARIA. [LegalHTML](https://2023.eswc-conferences.org/wp-content/uploads/2023/05/paper_Stellato_2023_LegalHTML.pdf) reaches a similar split with customized built-in elements (`is="lh-…"`), which need a script and which [Safari does not implement](https://caniuse.com/mdn-api_customelementregistry_builtin_element_support). The HTML standard describes `data-*` as private to a page or application; a published version of this format could register an attribute or use RDFa's `typeof` with the same values.

## One element for every level

The law treats the levels alike: each has a number, perhaps a heading, text, and levels of the next kind. The kind matters for citation, and `data-law` states it. One element means one rule for display, one for reading a path, and one for converting.

## No `chapeau`, `content`, `continuation`

In the corpus 804,281 of 804,509 text blocks carry the name their position gives. The names therefore add nothing to the tree, and they make an edit in one place (adding a first subparagraph) change the markup of another (the text before it).

The words still matter to a citation: “the matter preceding subparagraph (A)”. The paths `:lead`, `:after(n)` and `:tail` name the same places from the structure.

## `id` as the citation

USLM gives a level up to four identifiers: `@id`, `@identifier`, `@temporalId` and `num/@value`. `num/@value` can be read from the printed number in 99.6% or more of cases in every group. `@id` is a GUID that changes each time a file is generated, and takes 6 to 17 MB in each group. `@temporalId` does not occur in the corpus.

HTML allows any character except white space in an `id`, so a slash is legal. A path as `id` makes the citation the link. A CSS selector for one needs escaping (`#s4\/a\/2`), or the attribute form `[id="s4/a/2"]`.

Sections are named without the title or division above them because the law cites them that way, and because their numbers run through the Act. 82 of 8,717 scanned laws and 11 of 686 converted ones use a section number twice; their sections have the full path.

## Operations

USLM's `amendingAction` marks the verb alone, 46,323 times in the converted volumes. A program has to work out which quotation each verb governs and which provision the words are struck from. The reading is stated once, in the file, by `span[data-law=op]`.

Of the operations read by rule in the 2010 to 2023 volumes, about three in five have a target. The rest amend an Act that the file cites with no public law number or Code section, or in a way the rules do not read. A drafting tool knows the target when the text is written.

## Page breaks outside the text

USLM writes `137 STAT. 1113` as text inside a sentence. In USLM-H the label is an attribute, so the text of a paragraph is the words of the law. The style sheet shows it.

## Indentation

The Code in USLM 1 carries `indent0`, `indent1` and other classes on levels. Provisions at one depth carry different ones: at depth 1 in `derivable-style.json`, 35,685 have `indent1`, 32,600 `indent3` and 10,398 `indent0`. The USLM 2 files in the corpus have none on levels. The style sheets give one step for each level. An exact copy of a page's layout is outside the format; the PDF is the record of it.
