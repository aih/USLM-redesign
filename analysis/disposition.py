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
        ("pLaw statute", "`uslm-doc[type=act]`"),
        ("uscDoc", "`uslm-doc[type=code]`"),
        ("resolution constitutionalAmendment", "`uslm-doc[type=resolution]`"),
        ("statuteCompilation compiledAct", "`uslm-doc[type=compilation]`"),
        ("presidentialDoc", "`uslm-doc[type=presidential-document]`"),
        ("bill", "`uslm-doc[type=bill]`; the text of the bill is covered, its stage and sponsor data is out of scope"),
        ("meta", "`head`: `title`, `link[rel=canonical]`, `meta[name]`"),
        ("preface main", "removed; `header` holds the front matter and the levels are children of `uslm-doc`"),
        ("backMatter", "`footer`"),
        ("document lawDoc", "removed; a generic wrapper"),
        ("statutesAtLarge collection component volume publicLaws privateLaws concurrentResolutions presidentialDocs "
         "reorganizationPlans", "removed; one file is one law, and a volume is a list of links"),
    ]),
    ("Metadata", [
        ("citableAs docNumber congress session publicPrivate type docPart docPublicationName approvedDate property "
         "currentThroughPublicLaw docReleasePoint popularName startingPage endingPage startingProvision endingProvision "
         "provisionRange number",
         "`meta[name]` in `head`, or derived from `path`; printed ones are text in `header`"),
        ("processedBy processedDate createdDate", "`meta[name]`"),
        ("citableAsShortTitle containsShortTitle", "derived from `uslm-short-title`"),
        ("inlinePropertyElement metaElement set", "removed; abstract or generic"),
    ]),
    ("Levels", [
        ("title subtitle part subpart division subdivision chapter subchapter article subarticle section subsection "
         "paragraph subparagraph clause subclause item subitem subsubitem", "`uslm-…` with the same word"),
        ("level", "`uslm-level`"),
        ("courtRules courtRule", "`uslm-rule`"),
        ("reorganizationPlan", "`uslm-plan`"),
        ("appropriations", "`uslm-appropriation`, nested, with an id from its heading; `@level` is the nesting"),
        ("preliminary", "`uslm-level`"),
        ("num", "`uslm-num`; `@value` is the last step of the level's id"),
        ("heading", "`h1` to `h6`"),
        ("subheading headingText", "text of the heading"),
        ("chapeau content continuation", "removed; `p`, and position says which it is"),
        ("text", "removed; `p`"),
        ("crossHeading", "`uslm-cross-heading`"),
        ("appendix schedule", "`uslm-level` with its heading"),
    ]),
    ("Front and end matter of a law", [
        ("longTitle docTitle officialTitle", "`uslm-long-title`"),
        ("enactingFormula", "`uslm-enacting`"),
        ("resolvingClause", "`uslm-resolving`"),
        ("preamble recital", "`p` before the resolving clause"),
        ("action actionDescription", "`uslm-approved`"),
        ("signatures signature signatureDate autograph name role affiliation notation attestation endorsement",
         "`uslm-signature`"),
        ("enrolledDateline", "`p`"),
        ("legislativeHistory", "`uslm-note` with `topic`"),
    ]),
    ("Text", [
        ("p", "`p`"),
        ("inline span", "removed where it only carries `@class` or `@style`; `uslm-sc` where it says small capitals"),
        ("b i sub sup br img figure figCaption", "the HTML element of the same name"),
        ("center", "removed; the style sheet"),
        ("ref", "`a[href]`"),
        ("term", "`dfn`"),
        ("shortTitle", "`uslm-short-title`"),
        ("date", "`time[datetime]`"),
        ("proviso", "`uslm-proviso`"),
        ("quotedText", "`q`"),
        ("quotedContent", "`blockquote` around levels or blocks, `q` around words"),
        ("amendingAction", "`uslm-op`, holding the verb and its operands"),
        ("addedText deletedText ins del", "`uslm-op` in an instruction; a marked-up comparison of two texts is `ins` and `del`"),
        ("qualifier", "text"),
        ("block marker line", "removed; `p`, or an `id` on the element"),
        ("elided", "text"),
        ("fillIn checkBox", "text; forms are out of scope"),
        ("entity organization committee foreign", "removed as an element; the words stay"),
        ("abbr", "`abbr`"),
    ]),
    ("Notes and pages", [
        ("notes", "`uslm-notes`"),
        ("note statutoryNote editorialNote changeNote uscNote effectiveDateNote drafterNote editionNote organizationNote "
         "citationNote explanationNote findingAidsNote", "`uslm-note[topic]`"),
        ("footnote endnote", "`uslm-footnote`"),
        ("referenceMarker", "`a[role=doc-noteref]`"),
        ("sidenote", "`uslm-sidenote`"),
        ("sourceCredit authority source", "`uslm-source-credit`"),
        ("page", "`uslm-page[label]`, empty"),
        ("centerRunningHead leftRunningHead rightRunningHead slugLine ear endMarker", "removed; the page layout"),
        ("starPrint", "text"),
    ]),
    ("Tables, lists and contents", [
        ("table", "`table`"),
        ("layout header row column", "`table[role=presentation]`"),
        ("list listItem listContent listHeading", "`ul` and `li`; a numbered list item that is cited is a level"),
        ("toc", "`uslm-toc`"),
        ("referenceItem headingItem groupItem", "`li`, with `data-kind`; the entries under a group are an `ol` in its `li`; a column heading is `uslm-toc-head`"),
        ("designator", "`uslm-num`"),
        ("label target", "text of the `a`, and `uslm-locator`"),
        ("index tableOfTitlesAndChapters listOfAgencies listOfSectionsAffected listOfBillsEnacted listOfPublicLaws "
         "listOfPrivateLaws listOfConcurrentResolutions listOfProclamations popularNameIndex subjectIndex",
         "`uslm-toc` in a document of its own"),
        ("coverTitle coverText firstPageHeading firstPageSubheading", "removed; the volume's cover"),
        ("editorialContent", "`uslm-note`"),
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
