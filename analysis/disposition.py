"""What becomes of each USLM 2.1.0 element, with the number of times it occurs in the corpus.

    python analysis/disposition.py DIRECTORY-OF-USLM-2.1.0-SCHEMAS   → docs/uslm-elements.md

The rules are the table ROWS below; the counts are analysis/results/uslm-census.json's.
An element of the schema that no row names is an error.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
XSD = "{http://www.w3.org/2001/XMLSchema}"
GROUPS = ["statutes-scanned", "statutes-converted", "code-uslm1", "code-uslm2"]

# (heading, [(elements, what the XHTML form writes)])
ROWS: list[tuple[str, list[tuple[str, str]]]] = [
    ("Documents", [
        ("pLaw statute", "`article[data-law=act]`"),
        ("uscDoc", "`article[data-law=code]`"),
        ("resolution constitutionalAmendment", "`article[data-law=resolution]`"),
        ("statuteCompilation compiledAct", "`article[data-law=compilation]`"),
        ("presidentialDoc", "`article[data-law=presidential-document]`"),
        ("bill", "`article[data-law=bill]`; the text of the bill is covered, its stage and sponsor data is out of scope"),
        ("meta", "`head`: `title`, `link[rel=canonical]`, `meta[name]`"),
        ("preface main", "removed; `header` holds the front matter and the levels are children of `article`"),
        ("backMatter", "`footer`"),
        ("document lawDoc", "removed; a generic wrapper"),
        ("statutesAtLarge collection component volume publicLaws privateLaws concurrentResolutions presidentialDocs "
         "reorganizationPlans", "removed; one file is one law, and a volume is a list of links"),
    ]),
    ("Metadata", [
        ("citableAs docNumber congress session publicPrivate type docPart docPublicationName approvedDate property "
         "currentThroughPublicLaw docReleasePoint popularName startingPage endingPage startingProvision endingProvision "
         "provisionRange number",
         "`meta[name]` in `head`, or derived from `data-doc`; printed ones are text in `header`"),
        ("processedBy processedDate createdDate", "`meta[name]`"),
        ("citableAsShortTitle containsShortTitle", "derived from `cite[data-law=short-title]`"),
        ("inlinePropertyElement metaElement set", "removed; abstract or generic"),
    ]),
    ("Levels", [
        ("title subtitle part subpart division subdivision chapter subchapter article subarticle section subsection "
         "paragraph subparagraph clause subclause item subitem subsubitem", "`section[data-law=…]` with the same word"),
        ("level", "`section[data-law=level]`"),
        ("courtRules courtRule", "`section[data-law=rule]`"),
        ("reorganizationPlan", "`section[data-law=plan]`"),
        ("appropriations", "`section[data-law=appropriation]`, nested, with an id from its heading; `@level` is the nesting"),
        ("preliminary", "`section[data-law=level]`"),
        ("num", "`span[data-law=num]`; `@value` is the last step of the level's id"),
        ("heading", "`h1` to `h6`"),
        ("subheading headingText", "text of the heading"),
        ("chapeau content continuation", "removed; `p`, and position says which it is"),
        ("text", "removed; `p`"),
        ("crossHeading", "`p[data-law=cross-heading]`"),
        ("appendix schedule", "`section[data-law=level]` with its heading"),
    ]),
    ("Front and end matter of a law", [
        ("longTitle docTitle officialTitle", "`p[data-law=long-title]`"),
        ("enactingFormula", "`p[data-law=enacting]`"),
        ("resolvingClause", "`p[data-law=resolving]`"),
        ("preamble recital", "`p` before the resolving clause"),
        ("action actionDescription", "`p[data-law=approved]`"),
        ("signatures signature signatureDate autograph name role affiliation notation attestation endorsement",
         "`p[data-law=signature]`"),
        ("enrolledDateline", "`p`"),
        ("legislativeHistory", "`aside[data-law=note]` with `data-topic`"),
    ]),
    ("Text", [
        ("p", "`p`"),
        ("inline span", "removed where it only carries `@class` or `@style`; `span[data-law=sc]` where it says small capitals"),
        ("b i sub sup br img figure figCaption", "the HTML element of the same name"),
        ("center", "removed; the style sheet"),
        ("ref", "`a[href]`"),
        ("term", "`dfn`"),
        ("shortTitle", "`cite[data-law=short-title]`"),
        ("date", "`time[datetime]`"),
        ("proviso", "`span[data-law=proviso]`"),
        ("quotedText", "`q`"),
        ("quotedContent", "`blockquote` around levels or blocks, `q` around words"),
        ("amendingAction", "`span[data-law=op]`, holding the verb and its operands"),
        ("addedText deletedText ins del", "`span[data-law=op]` in an instruction; a marked-up comparison of two texts is `ins` and `del`"),
        ("qualifier", "text"),
        ("block marker line", "removed; `p`, or an `id` on the element"),
        ("elided", "text"),
        ("fillIn checkBox", "text; forms are out of scope"),
        ("entity organization committee foreign", "removed as an element; the words stay"),
        ("abbr", "`abbr`"),
    ]),
    ("Notes and pages", [
        ("notes", "`aside[data-law=notes]`"),
        ("note statutoryNote editorialNote changeNote uscNote effectiveDateNote drafterNote editionNote organizationNote "
         "citationNote explanationNote findingAidsNote", "`section[data-law=note][data-topic]`"),
        ("footnote endnote", "`aside[data-law=footnote]`"),
        ("referenceMarker", "`a[data-law=footnote-ref]`"),
        ("sidenote", "`aside[data-law=sidenote]`"),
        ("sourceCredit authority source", "`footer[data-law=source-credit]`"),
        ("page", "`span[data-law=page][data-page]`, empty"),
        ("centerRunningHead leftRunningHead rightRunningHead slugLine ear endMarker", "removed; the page layout"),
        ("starPrint", "text"),
    ]),
    ("Tables, lists and contents", [
        ("table", "`table`"),
        ("layout header row column", "`table[data-law=columns]`"),
        ("list listItem listContent listHeading", "`ul` and `li`; a numbered list item that is cited is a level"),
        ("toc", "`nav[data-law=contents]`"),
        ("referenceItem headingItem groupItem", "`li`, with `data-level`"),
        ("designator", "`span[data-law=num]`"),
        ("label target", "text of the `a`, and `span[data-law=page-number]`"),
        ("index tableOfTitlesAndChapters listOfAgencies listOfSectionsAffected listOfBillsEnacted listOfPublicLaws "
         "listOfPrivateLaws listOfConcurrentResolutions listOfProclamations popularNameIndex subjectIndex",
         "`nav[data-law=contents]` in a document of its own"),
        ("coverTitle coverText firstPageHeading firstPageSubheading", "removed; the volume's cover"),
        ("editorialContent", "`aside[data-law=note]`"),
    ]),
    ("Other document types, not covered", [
        ("amendment engrossedAmendment amendMeta amendPreface amendMain amendmentContent amendmentInstruction "
         "amendmentNumber officialTitleAmendment actionInstruction fragment statement purpose affected subject "
         "currentChamber distributionCode docStage relatedDocument relatedDocuments", "bills and amendment documents"),
        ("frDoc rule notice cfrDoc rules proposedRules notices agencyGroup rulePreamble wordsOfIssuance issue frDocId "
         "billingCode", "the Federal Register and the Code of Federal Regulations"),
        ("metaSenate for for-office for-sponsor for-staffer subject-field1 subject-field2 subject-field3 description "
         "received delivered staff peer-reviewed-by previous next", "the Senate's drafting data"),
    ]),
]


def main() -> None:
    schemas = Path(sys.argv[1])
    declared = set()
    for f in ("uslm-components-2.1.0.xsd", "uslm-table-module-2.1.0.xsd", "uslm-meta-senate.xsd"):
        declared |= {e.get("name") for e in etree.parse(str(schemas / f)).getroot().findall(XSD + "element")}
    census = json.loads((ROOT / "analysis/results/uslm-census.json").read_text())
    placed = [e for _, rows in ROWS for els, _ in rows for e in els.split()]
    twice = {e for e in placed if placed.count(e) > 1}
    missing = declared - set(placed)
    if twice or missing:
        sys.exit(f"named twice: {sorted(twice)}\nnot placed: {sorted(missing)}")
    out = ["# USLM elements and what replaces them", "",
           "Generated by `analysis/disposition.py` from the element declarations of USLM 2.1.0 and the counts in",
           "`analysis/results/uslm-census.json`. The four counts are the scanned Statutes at Large, the converted Statutes",
           "at Large, the Code in USLM 1 and the Code in USLM 2; [citation-analysis.md](citation-analysis.md) lists the files.", ""]
    for title, rows in ROWS:
        out += [f"## {title}", "", "| USLM | XHTML form | Scanned | Converted | Code 1.x | Code 2.x |", "|---|---|--:|--:|--:|--:|"]
        for els, becomes in rows:
            names = [e for e in els.split() if e in declared]
            n = [sum(census[g]["elements"].get(e, 0) for e in names) for g in GROUPS]
            out.append(f"| {', '.join(f'`{e}`' for e in names)} | {becomes} | " + " | ".join(f"{x:,}" for x in n) + " |")
        out.append("")
    unused = sorted(e for e in declared if not any(census[g]["elements"].get(e) for g in GROUPS))
    out += ["## Elements with no occurrence in the corpus", "", f"{len(unused)} of {len(declared)}: " +
            ", ".join(f"`{e}`" for e in unused) + ".", ""]
    (ROOT / "docs" / "uslm-elements.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
