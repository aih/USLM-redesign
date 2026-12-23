# USLM-H 0.1: United States legislative markup in XHTML

Draft for review. USLM-H is a working name.

A USLM-H document is an XHTML document that holds one Act, one title of the United States Code, or an excerpt of either. It uses the elements of HTML, and one attribute, `data-law`, to say what an element is in law. The grammar is [`schema/uslm-h.rnc`](../schema/uslm-h.rnc); the rules a grammar cannot state are in [`uslmh/check.py`](../uslmh/check.py). [rationale.md](rationale.md) gives the reasons for the choices.

## A section

The opening of 16 U.S.C. 45f, indented here for reading:

```html
<article data-law="code" data-doc="/us/usc/t16">
  <section data-law="section" id="s45f">
    <h2><span data-law="num">§ 45f.</span> Mineral King Valley addition authorized</h2>
    <section data-law="subsection" id="s45f/a">
      <h3><span data-law="num">(a)</span> Statement of Purpose.—</h3>
      <p>It is the purpose of this section to—</p>
      <section data-law="paragraph" id="s45f/a/1">
        <span data-law="num">(1)</span>
        <p>assure the preservation for this and future generations of …; and</p>
      </section>
      <section data-law="paragraph" id="s45f/a/2">
        <span data-law="num">(2)</span>
        <p>enhance the ecological values and public enjoyment of such area …</p>
      </section>
    </section>
  </section>
</article>
```

## Document

- The syntax is XML, in the namespace `http://www.w3.org/1999/xhtml`. The file parses to the same tree as `text/html`. For that, an empty element other than `br`, `img`, `col`, `meta` and `link` is written with a start tag and an end tag.
- `article[data-doc]` holds the law. `data-doc` is its identifier: `/us/pl/118/34`, `/us/act/1935-08-14/ch531`, `/us/usc/t42`. `data-law` on `article` is `act`, `code`, `resolution`, `bill`, `compilation` or `presidential-document`.
- `h1` is the document's title. `header` holds the front matter as `p` elements: `number`, `long-title`, `enacting`, `resolving`. `footer` holds `approved`, `signature` and the legislative history.
- Metadata is `title`, `link[rel=canonical]` and `meta[name]` in `head`.
- `class`, `style` and `title` attributes are for display. A processor can drop them without changing the law or its structure.
- White space between blocks has no meaning.

## Levels

Every level, from a division to a subsubitem, is `<section data-law="KIND">`. `KIND` is the word the law uses: `division`, `subdivision`, `title`, `subtitle`, `chapter`, `subchapter`, `part`, `subpart`, `article`, `subarticle`, `section`, `subsection`, `paragraph`, `subparagraph`, `clause`, `subclause`, `item`, `subitem`, `subsubitem`, `rule`, `plan`, `appropriation`, and `level` for one the law gives no name.

A level contains, in this order:

1. its number, `<span data-law="num">`, as printed: `(a)`, `SEC. 101.`, `TITLE IV—`;
2. its heading, `h2` to `h6`; when the number comes first on the heading's line, it is inside the heading;
3. text blocks and levels, in the order printed;
4. in the Code, its source credit and notes.

A heading's rank is one more than the number of headed levels above it, to a limit of `h6`.

The same markup is used for all three positions of text in a level:

| Position | USLM | USLM-H |
|---|---|---|
| Level with text and nothing below | `content` | `p` |
| Text before the first sublevel | `chapeau` | `p` |
| Text between or after sublevels | `continuation` | `p` |

A `p` is one undesignated block, and holds only phrasing content. Two undesignated paragraphs are two `p` elements. When a table, a quotation or a list interrupts a sentence, the text after it is `<p data-cont="">`.

`data-status` is `repealed`, `omitted`, `transferred`, `renumbered`, `reserved`, `expired` or `terminated`. A level that stands for several (`§§ 12 to 15. Repealed.`) has the first number in `id` and the last in `data-through`.

## Paths

A level's `id` is its citation, outermost first, with the designators as the law prints them.

| Citation | `id` |
|---|---|
| section 4(a)(2)(B) | `s4/a/2/B` |
| title I, subtitle A | `tI/stA` |
| section 101 of title I | `s101` |
| division C, title III, section 306, where the law has another section 306 | `dC/tIII/s306` |
| the second subsection (a) of section 4 | `s4/a~2` |
| an Act's first section, printed without a number | `s1` |

Prefixes: `d` division, `sd` subdivision, `t` title, `st` subtitle, `ch` chapter, `sch` subchapter, `pt` part, `spt` subpart, `art` article, `sart` subarticle, `s` section, `r` rule. Levels below a section have no prefix. An en dash in a number is a hyphen in a path. Case is kept.

The identifier of a provision is `data-doc`, a slash and the `id`: `/us/usc/t16/s45f/c/5`. In a browser it is the document's address, `#` and the `id`.

A path with the levels above a section (`tI/s101`) reaches the same section as `s101`.

Levels inside quoted text have no `id`. They become provisions of another law, at the path the operation gives.

### Parts without a designator

Citations name parts that have no number of their own. A path names one with a step that begins with a colon. No attribute is stored for these; they are read from the structure.

| Language | Step |
|---|---|
| the matter preceding paragraph (1) | `:lead` |
| the matter following paragraph (2) | `:after(2)` |
| the flush text at the end | `:tail` |
| the heading; the designation | `:heading`, `:num` |
| the second undesignated paragraph | `:p(2)` |
| the first sentence; the last sentence | `:sentence(1)`, `:sentence(last)` |
| the first proviso | `:proviso(1)` |
| the definition of “covered entity” | `:term(covered-entity)` |
| the matter under the heading “Salaries and Expenses” | `:under(salaries-and-expenses)` |
| the item relating to section 101 in the table of contents | `:toc(s101)` |
| 42 U.S.C. 1983 note | `/us/usc/t42/s1983:note` |

Steps combine: `s4/a:lead:sentence(2)`. `python -m uslmh find FILE PATH` prints the text at a path.

`:sentence` is counted by rule from the punctuation, with a list of abbreviations. The rule is part of the format (`uslmh/find.py`).

## References

```html
<a href="/us/usc/t42/s1395x/s/2">section 1861(s)(2) of the Social Security Act</a>
(<a href="/us/usc/t42/s1395x/s/2" data-law="parallel">42 U.S.C. 1395x(s)(2)</a>)
```

- A reference is `a`, with a path in `href`. Inside the same document it is a fragment: `href="#s4/a/2"`.
- The element covers the whole citation, from the innermost level named to the law: “paragraph (1) of section 5 of the X Act”.
- “Paragraphs (1) and (3)” is two references. “Paragraphs (1) through (4)” is one, with `data-through` on the last.
- `data-extent="et-seq"` marks a citation of an Act by its first section.
- `data-law="parallel"` marks a second citation of the same provision.
- “This section”, “this title” and “paragraph (1)” of the same section can be left unmarked. A reader resolves them by climbing from the place where they stand.
- “Such Act”, “such section” and other references to an antecedent are marked where they are resolved.

## Amendments

```html
<p>… is amended in subparagraph (B) by
  <span data-law="op" data-op="replace" data-target="/us/usc/t42/s1395x/s/2/B">striking
    “<q data-law="old">2023</q>” and inserting “<q data-law="new">2025</q>”</span>;</p>
```

An operation is `span[data-law=op]` around the verb and its operands.

| Attribute | Values |
|---|---|
| `data-op` | `strike`, `insert`, `replace`, `restate` (amended to read as follows), `redesignate`, `move`, `repeal` |
| `data-target` | the path of the provision the operation acts on |
| `data-pos` | for an insertion: `start`, `end`, `before`, `after`, `before-end` (before the closing punctuation) |
| `data-count` | which occurrence: `all`, `last`, or a number; absent, the only one |
| `data-extent` | `to-end`: strike this and all that follows |

Operands are `q` for quoted words, `a` for a provision named by its designator, and `span` for a description, with `data-law` giving the role: `old`, `new`, `at` (the place of an insertion) or `through` (the end of a run struck). A described mark has its text in `data-text`: “the period at the end” is `<span data-law="old" data-text=".">`.

A new provision is a `blockquote[data-law=new]` after the operation's `p`, with its levels marked like any others:

```html
<p>… by <span data-law="op" data-op="insert" data-pos="end" data-target="/us/usc/t42/s1983/a">adding at the end the following:</span></p>
<blockquote data-law="new">
  <section data-law="paragraph"><span data-law="num">“(3)</span><p>In any case …”</p></section>
</blockquote>
<p data-cont="">.</p>
```

The words of the Act, quotation marks and punctuation included, are the text of the document. The attributes add to them and replace none.

## Other inline elements

| Element | Use |
|---|---|
| `dfn` | a term where it is defined |
| `cite[data-law=short-title]` | the name an Act gives itself; `data-for` names the provision that has the name, if it is not the whole Act |
| `time[datetime]` | a date |
| `span[data-law=proviso]` | “*Provided*, That …” |
| `span[data-law=sc]` | words the law prints in small capitals inside other text |
| `i`, `b`, `sub`, `sup`, `br`, `abbr` | as in HTML |
| `span[data-law=page]` | a page break: empty, with the label in `data-page` |
| `math` | MathML |

## Notes, tables and contents

- `aside[data-law=sidenote]` is a marginal note, and comes after the block it stands beside.
- `aside[data-law=footnote]` is a footnote, reached from `a[data-law=footnote-ref]`.
- `footer[data-law=source-credit]` is the source credit of a section of the Code. `aside[data-law=notes]` holds its notes, each a `section[data-law=note]` with `data-topic`.
- `table` is an HTML table. `table[data-law=columns]` is text set in columns.
- `nav[data-law=contents]` is a printed table of contents: an `ol` of `li`, each with the number, the heading as a link, and `data-level`.

A program that reads the law's words leaves out `aside`, `nav`, `footer`, `[data-law=footnote-ref]` and `[data-law=page]`.

## Style sheets

| File | Display |
|---|---|
| [`css/base.css`](../css/base.css) | the ladder of levels, links, tables, notes, print |
| [`css/uscode.css`](../css/uscode.css) | the Code as printed: headings on their own line |
| [`css/statutes.css`](../css/statutes.css) | a slip law: run-in small-capital headings, notes in the margin |

The rules select on `data-law` and position. Indentation is one step for each level. Changing the edition is changing the `link` in `head`. In `statutes.css`, `class="show-operations"` on `article` shows each operation with its target.

## Limits of this draft

- It covers Acts, joint resolutions, the Code and compilations. Bill stages and sponsors, the Federal Register and the Code of Federal Regulations are not covered.
- `move`, `data-extent="to-end"` with a `through` operand, and amendments to a table have a form here and few or no tested examples.
- The period after a quoted block stands on a line of its own in the style sheets.
- Effective dates of provisions and versions of a provision over time are not in the markup. A document is the law at one date.
- “The last clause” of a sentence, where the clauses have no designators, has no step.
- An amendment that states a rule for the whole Code (“each reference to X is deemed a reference to Y”) has no operation.
