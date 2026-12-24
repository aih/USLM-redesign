# Appropriations acts and budget resolutions

These documents place much of their text under headings with no number. This page describes the structure, how the law cites it, and what USLM-H does with it. The counts are from [`analysis/appropriations.py`](../analysis/appropriations.py) over the 14 Statutes at Large volumes of the corpus ([`appropriations.json`](../analysis/results/appropriations.json)).

**Finding.** `p` holds the text of both. What they need is a level for each heading and a path built from headings. Two examples are in the repository: [a title of the 2023 appropriations act](../examples/pl-117-328-dE-tIII.xhtml) and [a section of the 1996 budget resolution](../examples/hconres-104-178-s104.xhtml).

## Appropriations acts

A title of the Act holds headings for a department or agency, and under them headings for accounts. An account has one or more paragraphs with an amount and its conditions.

```html
<uslm-title id="dE/tIII">
  <h3><uslm-num>TITLE III</uslm-num> THE JUDICIARY</h3>
  <uslm-appropriation id="dE/tIII:under(supreme-court-of-the-united-states)">
    <h4>Supreme Court of the United States</h4>
    <uslm-appropriation id="dE/tIII:under(supreme-court-of-the-united-states):under(salaries-and-expenses)">
      <h5>salaries and expenses</h5>
      <p>For expenses necessary for the operation of the Supreme Court, … $109,551,000, of which …</p>
      <p>In addition, there are appropriated such sums as may be necessary …</p>
    </uslm-appropriation>
  </uslm-appropriation>
</uslm-title>
```

| | |
|---|--:|
| Headings of appropriations (`appropriations` in USLM) | 15,083 |
| With text | 11,550 |
| Over other headings only | 3,444 |
| With more than one paragraph | 1,485 |
| With a proviso | 5,383 |
| With a dollar amount | 10,461 |
| With a line under the heading: “(including transfer of funds)” | 1,086 |
| With numbered paragraphs or subsections inside | 148 |

- **Text.** An account's text is `p`. USLM calls it `content`, and in 29 accounts of the scanned volumes `chapeau`. The words are of one kind.
- **Nesting.** USLM's `@level` is `major`, `intermediate` or `small`, for the size of the type. 212 of the 9,970 nested headings are printed at the same size as the heading they stand under, or larger. USLM-H keeps the nesting and drops `@level`.
- **The line under a heading**, such as “(including transfer of funds)” or “(rescission)”, is a `uslm-cross-heading` after the heading. It is not part of the path. Conversion back writes `subheading`.
- **Provisos** are `uslm-proviso` inside the `p`, and `:proviso(2)` names one.
- **Amounts** are text. The volumes have 30,519 in these accounts, and neither USLM nor USLM-H marks them. An amount often has limits on part of it (“of which $1,500,000 shall remain available until expended”), so an element for it would need the purpose, the period and the whole it is part of. That is a separate design.

### Citations of a heading

An Act cites an account by its heading: “under this heading”, “under the heading ‘Economic Support Fund’ in this Act”. The converter gives every heading an id. 66 of the 15,083 repeat another under the same headings and end in `~2` or a higher number.

A heading alone can be ambiguous. 11,285 of the 15,083 occur once in their Act; `Salaries and Expenses` occurs seven times in the title above.

| Citations of a heading “in this Act”, “in this title” or “in this division” | |
|---|--:|
| All | 497 |
| One place has the heading | 361 |
| One place has it with the agency: “Department of Transportation—Federal Highway Administration—…” | 14 |
| Several places | 99 |
| None: words that differ from the heading, or the heading of a title | 23 |

“This Act” in a division is read as the division, as section 3 of Public Law 115–31 and the like sections of other omnibus acts provide. Of the 99, 91 are in the volume for 2017. Most are in division J of Public Law 115–31, where an account such as “Economic Support Fund” is in title III and again in title VIII for overseas contingency operations. The citation does not say which.

A path can leave out the headings between: `dE/tIII:under(fees-of-jurors-and-commissioners)` finds the account when one level in the title has that heading. `find` returns nothing when several do.

`python -m uslmh read` prints an account with every heading above it, up to the title or division.

## Budget resolutions

A concurrent resolution on the budget gives figures by function and by fiscal year. The volumes have three markups for the same text:

| Resolution | Markup of “Fiscal year 1998:” and its like |
|---|---|
| H. Con. Res. 307, 96th Congress (1980) | `listContent` in a `listItem` |
| H. Con. Res. 310, 101st Congress (1990) | `listContent` in a `listItem` |
| H. Con. Res. 178, 104th Congress (1996) | the last `p` of the first `chapeau`, and then a `chapeau` before each later list |
| S. Con. Res. 3 and H. Con. Res. 71, 115th Congress (2017) | the `heading` of a `level` with no number |

USLM-H uses the last one, a `uslm-level` with a heading, for the 1996 resolution as well: 120 fiscal years in 20 paragraphs. Before this, the figure for 1998 was `s104/1/A~2`; it is now `s104/1:under(fiscal-year-1998)/A`. The function, “National Defense (050):”, stays as the paragraph's text because it is printed there; the 2017 files mark it as the paragraph's heading.

The lists of 1980 and 1990 stay HTML lists. The files do not mark their items as levels, so the items have no path. New markup of such a resolution would use the same levels as 1996.

## Limits

- A heading that is misspelled or changed in a citation is not found.
- The converter reads parallel headings from the words. A line that heads a list in other words (“On-budget” and “Off-budget”) stays `p`.
- The amendments in these Acts that cite a heading of another Act (“under the heading … in title II of division J of Public Law 117–58”) get no target from the converter.
