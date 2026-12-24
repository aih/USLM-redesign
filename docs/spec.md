# USLM-H 0.2: United States legislative markup in XHTML

Draft for review. USLM-H is a working name.

A USLM-H document is an XHTML document that holds one Act, one title of the United States Code, or an excerpt of either. The parts of a law are custom elements whose names begin `uslm-`: `<uslm-chapter>`, `<uslm-section>`, `<uslm-clause>`. HTML's elements are used where HTML has the thing itself: `p`, `h1` to `h6`, `a`, `q`, `blockquote`, `table`, `ol`, `dfn`, `time`. The grammar is [`schema/uslm-h.rnc`](../schema/uslm-h.rnc); the rules a grammar cannot state are in [`uslmh/check.py`](../uslmh/check.py). [rationale.md](rationale.md) gives the reasons for the choices.

## A section

The opening of 16 U.S.C. 45f, indented here for reading:

```html
<uslm-doc type="code" path="/us/usc/t16">
  <uslm-section id="s45f">
    <h2><uslm-num>§ 45f.</uslm-num> Mineral King Valley addition authorized</h2>
    <uslm-subsection id="s45f/a">
      <h3><uslm-num>(a)</uslm-num> Statement of Purpose.—</h3>
      <p>It is the purpose of this section to—</p>
      <uslm-paragraph id="s45f/a/1">
        <uslm-num>(1)</uslm-num>
        <p>assure the preservation for this and future generations of …; and</p>
      </uslm-paragraph>
      <uslm-paragraph id="s45f/a/2">
        <uslm-num>(2)</uslm-num>
        <p>enhance the ecological values and public enjoyment of such area …</p>
      </uslm-paragraph>
    </uslm-subsection>
  </uslm-section>
</uslm-doc>
```

## Names

- One prefix, `uslm-`, serves Acts, the Code, resolutions and compilations. The kind of document is `type` on `uslm-doc`.
- After the prefix is the word the law uses, in lower case, with hyphens between words.
- On a `uslm-` element an attribute has a plain name (`status`, `target`). On an HTML element it begins `data-`.
- The elements need no script. A style sheet gives them `display: block`; a browser shows an element it does not define inline.

## Document

- The syntax is XML, in the namespace `http://www.w3.org/1999/xhtml`. The file parses to the same tree as `text/html`. For that, an empty element other than `br`, `img`, `col`, `meta` and `link` is written with a start tag and an end tag.
- `uslm-doc` holds the law. `path` is its identifier: `/us/pl/118/34`, `/us/act/1935-08-14/ch531`, `/us/usc/t42`. `type` is `act`, `code`, `resolution`, `bill`, `compilation` or `presidential-document`.
- `h1` is the document's title. `header` holds the front matter: `uslm-number`, `uslm-long-title`, `uslm-enacting`, `uslm-resolving`. `footer` holds `uslm-approved`, `uslm-signature` and the legislative history.
- Metadata is `title`, `link[rel=canonical]` and `meta[name]` in `head`.
- `class`, `style` and `title` attributes are for display. A processor can drop them without changing the law or its structure.
- White space between blocks has no meaning.

## Levels

Every level is an element named for its kind: `uslm-division`, `uslm-subdivision`, `uslm-title`, `uslm-subtitle`, `uslm-chapter`, `uslm-subchapter`, `uslm-part`, `uslm-subpart`, `uslm-article`, `uslm-subarticle`, `uslm-section`, `uslm-subsection`, `uslm-paragraph`, `uslm-subparagraph`, `uslm-clause`, `uslm-subclause`, `uslm-item`, `uslm-subitem`, `uslm-subsubitem`, `uslm-rule`, `uslm-plan`, `uslm-appropriation`, and `uslm-level` for one the law gives no name.

A level contains, in this order:

1. its number, `<uslm-num>`, as printed: `(a)`, `SEC. 101.`, `TITLE IV—`;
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

A line over one of several lists in a level, such as “Fiscal year 1998:”, is a heading. The heading and its list are a `uslm-level` with no number.

[text-elements.md](text-elements.md) has the study behind this.

A `p` is one undesignated block, and holds only phrasing content. Two undesignated paragraphs are two `p` elements. When a table, a quotation or a list interrupts a sentence, the text after it is `<p data-cont="">`.

`status` is `repealed`, `omitted`, `transferred`, `renumbered`, `reserved`, `expired` or `terminated`. A level that stands for several (`§§ 12 to 15. Repealed.`) has the first number in `id` and the last in `through`.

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
| title III, under “Federal Judicial Center”, under “Salaries and Expenses” | `tIII:under(federal-judicial-center):under(salaries-and-expenses)` |
| section 104(1), under “Fiscal year 1998”, subparagraph (A) | `s104/1:under(fiscal-year-1998)/A` |

A level with a heading and no number has `:under(…)` in its `id`, with the heading in small letters and hyphens for spaces and punctuation, cut at 80 characters. The headings above it come first. A path can leave those out when one level at that place has the heading: `tIII:under(federal-judicial-center)`.

Prefixes: `d` division, `sd` subdivision, `t` title, `st` subtitle, `ch` chapter, `sch` subchapter, `pt` part, `spt` subpart, `art` article, `sart` subarticle, `s` section, `r` rule. Levels below a section have no prefix. An en dash in a number is a hyphen in a path. Case is kept.

The identifier of a provision is the document's `path`, a slash and the `id`: `/us/usc/t16/s45f/c/5`. In a browser it is the document's address, `#` and the `id`.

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
| the second row of the table | `:table(1):row(2)` |
| 42 U.S.C. 1983 note; 51 U.S.C. note | `/us/usc/t42/s1983:note`, `/us/usc/t51:note` |
| the note headed “Short Title” | `/us/usc/t42/s1983:note(short-title)` |

Steps combine: `s4/a:lead:sentence(2)`. `python -m uslmh find FILE PATH` prints the text at a path. `python -m uslmh read FILE PATH` prints a provision with the number, heading and lead-in of each level above it, and the text that closes its list. A level can have more than one list. Text that ends with a dash or colon leads into the list after it, and a lead-in that begins with a small letter goes on with the sentence before it. [text-elements.md](text-elements.md#what-reading-a-provision-needs) has the rule in full.

`:sentence` is counted by rule from the punctuation, with a list of abbreviations. The rule is part of the format (`uslmh/find.py`).

### A version of a provision

A path names a provision whatever its wording. A release or a date after `@` names one version of it.

| Path | Meaning |
|---|---|
| `/us/usc/t42/s1983` | the section |
| `/us/usc/t42/s1983@119-121` | the section as of release point 119-121 |
| `/us/usc/t5/s1/a@2013-05-02` | the subsection in effect on that date, the form USLM has |

[Versions](#versions) gives the markup.

## References

```html
<a href="/us/usc/t42/s1395x/s/2">section 1861(s)(2) of the Social Security Act</a>
(<a href="/us/usc/t42/s1395x/s/2" data-parallel="">42 U.S.C. 1395x(s)(2)</a>)
```

- A reference is `a`, with a path in `href`. Inside the same document it is a fragment: `href="#s4/a/2"`.
- The element covers the whole citation, from the innermost level named to the law: “paragraph (1) of section 5 of the X Act”.
- “Paragraphs (1) and (3)” is two references. “Paragraphs (1) through (4)” is one, with `data-through` on the last.
- `data-extent="et-seq"` marks a citation of an Act by its first section.
- `data-parallel` marks a second citation of the same provision.
- “This section”, “this title” and “paragraph (1)” of the same section can be left unmarked. A reader resolves them by climbing from the place where they stand.
- “Such Act”, “such section” and other references to an antecedent are marked where they are resolved.

## Amendments

```html
<p>… is amended in subparagraph (B) by
  <uslm-op type="replace" target="/us/usc/t42/s1395x/s/2/B">striking
    “<uslm-old><q>2023</q></uslm-old>” and inserting “<uslm-new><q>2025</q></uslm-new>”</uslm-op>;</p>
```

An operation is `uslm-op` around the verb and its operands.

| Attribute | Values |
|---|---|
| `type` | `strike`, `insert`, `replace`, `restate` (amended to read as follows), `redesignate`, `move`, `repeal` |
| `target` | the path of the provision the operation acts on; several paths, with spaces between, for “are each amended” |
| `pos` | for an insertion: `start`, `end`, `before`, `after`, `before-end` (before the closing punctuation) |
| `count` | which occurrence: `all`, `last`, or a number; absent, the only one |
| `extent` | `to-end`: strike this and all that follows |

The operands are elements named for their role: `uslm-old`, `uslm-new`, `uslm-at` (the place of an insertion) and `uslm-through` (the end of a run struck). An operand holds a `q` for quoted words, an `a` for a provision named by its designator, or plain words for a description. A described mark has its text in `text`: “the period at the end” is `<uslm-old text=".">the period at the end</uslm-old>`.

New provisions are a `uslm-new` after the operation's `p`. It holds a `blockquote`, with the levels marked like any others:

```html
<p>… by <uslm-op type="insert" pos="end" target="/us/usc/t42/s1983/a">adding at the end the following:</uslm-op></p>
<uslm-new><blockquote>
  <uslm-paragraph><uslm-num>“(3)</uslm-num><p>In any case …”</p></uslm-paragraph>
</blockquote></uslm-new>
<p data-cont="">.</p>
```

The words of the Act, quotation marks and punctuation included, are the text of the document. The attributes add to them and replace none.

## Other inline elements

| Element | Use |
|---|---|
| `dfn` | a term where it is defined |
| `uslm-short-title` | the name an Act gives itself; `for` names the provision that has the name, if it is not the whole Act |
| `time[datetime]` | a date |
| `uslm-proviso` | “*Provided*, That …” |
| `uslm-sc` | words the law prints in small capitals inside other text |
| `i`, `b`, `sub`, `sup`, `br`, `abbr` | as in HTML |
| `uslm-page` | a page break: empty, with the label in `label` |
| `math` | MathML |

## Notes and tables

- `uslm-sidenote` is a marginal note, and comes after the block it stands beside.
- `uslm-footnote` is a footnote, reached from `a[role=doc-noteref]`.
- `uslm-source-credit` is the source credit of a section of the Code. `uslm-notes` holds its notes, each a `uslm-note` with `topic`.
- `table` is an HTML table. `table[role=presentation]` is text set in columns.

## Tables of contents

```html
<uslm-toc>
  <uslm-toc-head><span>Sec.</span></uslm-toc-head>
  <ol>
    <li data-kind="title"><a href="#tI"><uslm-num>TITLE I—</uslm-num> FEDERAL AVIATION PROGRAMS</a>
      <ol>
        <li data-kind="section"><a href="#s101"><uslm-num>Sec. 101.</uslm-num> Airport improvement program.</a></li>
      </ol>
    </li>
  </ol>
</uslm-toc>
```

- An entry is an `li`. Entries nest as the levels they name do.
- An entry holds one link, or a `span` where the file has no such level: the number as printed, then the heading as printed.
- `data-kind` is the kind of level. `data-status` is a level's status. `data-through` is the last level of a range (`Secs. 12 to 15`).
- `uslm-locator` after the link is what is printed beside the entry: a page, or the number of a chapter's first section.
- `uslm-toc-head` holds the words over the columns, at the top of the table or over the entries of one group.
- `uslm-toc[origin]` is `enacted` (the default), `editorial` for a table the Office of the Law Revision Counsel wrote, or `generated`. `uslm-toc[of]` is the path of the level the table lists, where that is not the level it stands in.
- In an instruction, new entries are a `uslm-toc` in the `blockquote` of `uslm-new`, with one entry or many.

[tables-of-contents.md](tables-of-contents.md) has the study behind this.

A program that reads the law's words leaves out `uslm-sidenote`, `uslm-footnote`, `uslm-note`, `uslm-notes`, `uslm-source-credit`, `uslm-page`, `footer`, `a[role=doc-noteref]`, and a `uslm-toc` whose `origin` is `editorial` or `generated`.

## Versions

A file is the law at one release. These attributes connect it to the releases before it.

| Attribute | On | Value |
|---|---|---|
| `release` | `uslm-doc` | the release point the file is: `119-154` |
| `history` | `uslm-doc` | the first release the file was compared with |
| `since` | a level, `uslm-notes`, `uslm-note`, `uslm-source-credit` | the release in which its wording last changed |
| `was` | a level | the path and release it had before a renumbering: `s1396a/b@119-99` |
| `effective`, `expires` | a level | the first date it is in effect, and the first date it is not |
| `data-guid` | a level | the `@id` of the USLM file, kept on request |

```html
<uslm-doc type="code" path="/us/usc/t16" release="119-154" history="119-99">
  <uslm-section id="s5">
    <h2><uslm-num>§ 5.</uslm-num> Parks</h2>
    <uslm-subsection id="s5/a">…</uslm-subsection>
    <uslm-subsection id="s5/b" since="119-121">…</uslm-subsection>
  </uslm-section>
</uslm-doc>
```

- `since` on a level is about its own number, heading and text, and the list of levels in it. A change in paragraph (2) marks paragraph (2). Adding or removing a paragraph marks the level around it.
- A level without `since` has the value of the level around it. The outermost has `history`, which means “no change since then”.
- The version of a whole provision is the latest `since` in it. Above, section 5 is `/us/usc/t16/s5@119-121` and subsection (a) is `/us/usc/t16/s5/a@119-99`.
- That name is unique to the wording. It stays the same in later releases until the wording changes.
- The words are compared without white space. A change in links or markup alone is not a new version.
- Notes and source credits have their own `since`.
- Release points are ordered by Congress, law number, laws left out and update: `119-102not101`, `119-102`, `119-103`.
- Where a document holds two versions of one provision, the later has its date in the `id`: `s1` and `s1@2027-01-01`.
- An enacted law has one version and needs none of these. A compilation is versioned as the Code is, with the last law it includes as `release`.

`python -m uslmh stamp NEW --previous OLD` writes `history`, `since` and `was`. `python -m uslmh version FILE PATH` prints the version of a provision, and with `@RELEASE` says whether the file has the wording of that release.

## Style sheets

| File | Display |
|---|---|
| [`css/base.css`](../css/base.css) | the ladder of levels, links, tables, notes, print |
| [`css/uscode.css`](../css/uscode.css) | the Code as printed: headings on their own line |
| [`css/statutes.css`](../css/statutes.css) | a slip law: run-in small-capital headings, notes in the margin |

The rules select on element names and position. Indentation is one step for each level. Changing the edition is changing the `link` in `head`. In `statutes.css`, `class="show-operations"` on `uslm-doc` shows each operation with its target.

## Limits of this draft

- It covers Acts, joint resolutions, the Code and compilations. Bill stages and sponsors, the Federal Register and the Code of Federal Regulations are not covered.
- `move`, a `target` of several paths, `extent="to-end"` with a `uslm-through` operand, and amendments to a table have a form here and few or no tested examples.
- The period after a quoted block stands on a line of its own in the style sheets.
- `effective` and `expires` are not filled by the converter. The Code states these dates in notes. A date in a path needs a table of release dates to be resolved.
- “The last clause” of a sentence, where the clauses have no designators, has no step.
- An amendment that states a rule for the whole Code (“each reference to X is deemed a reference to Y”) has no operation.
