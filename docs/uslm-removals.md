# Markup to remove from USLM

[uslm-elements.md](uslm-elements.md) lists all 249 elements with their replacements and counts. This page groups the removals.

## Text containers named by position

`chapeau`, `content`, `continuation` and `text` become `p`. The position in the level gives the name in 751,120 of 751,345 blocks. 224 of the 225 others are in the scanned volumes. [text-elements.md](text-elements.md) has the analysis.

## Repeated identifiers

| Attribute | Occurrences | Replaced by |
|---|--:|---|
| `@id` (a GUID) | 680,012 | `@id` with the citation path, and `since` for the version ([versions.md](versions.md)); kept as `data-guid` on request |
| `@identifier` | 394,607 | the same `@id`, under `uslm-doc[path]` |
| `num/@value` | 888,624 `@value` in all | the last step of the path |
| `@temporalId` | 0 | the same path |

The three USLM groups with `@id` spend 6.3, 17.0 and 6.3 MB on it.

## Style in the content

`@class` occurs 2,182,099 times and `@style` 1,816,304 times. Together they are 19.8% of the scanned files, 28.6% of the converted ones, and 15.0% and 15.4% of the Code. They hold typesetting instructions (`-uslm-lc:I580467`), indents, font sizes and leader dots. The style sheets take their place. Also removed: `@leaders`, `@leaderChar`, `@leaderAlign`, `@stubHierarchy`, `@verticalSpace`, `@blockStyle`, `@renderingPosition`, `@orientation`, `@addedDisplayStyle`, `@deletedDisplayStyle`, `center`, and `inline` where it has only a class.

Small capitals that carry meaning inside other text stay as `uslm-sc`.

## The printed page

`centerRunningHead`, `leftRunningHead`, `rightRunningHead`, `slugLine`, `ear`, `endMarker`, `coverTitle`, `coverText` and `firstPageHeading` go. A page break stays as an empty element, because the law is cited by page.

## Wrappers

`main`, `preface`, `document`, `lawDoc`, `collection`, `component`, `block`, `listContent`, `docTitle`, `actionDescription`. The volume wrappers go with them, and a file holds one law.

## Tables of contents

`toc`, `index`, `tocItem`, `referenceItem`, `groupItem`, `headingItem`, `designator`, `label`, `target` and the `layout` rows that hold a table of contents become `uslm-toc` with a nested list. [tables-of-contents.md](tables-of-contents.md) has the analysis.

## Duplicate note types

Eleven note elements (`statutoryNote`, `editorialNote`, `changeNote` and others) become `note` with a topic. `editorialNote`, `organizationNote` and `explanationNote` occur 232 times together, the other eight never.

## Attributes with no occurrence

`@pos`, `@posText`, `@posCount`, `@portion`, `@partial`, `@scope`, `@inEffect`, `@startPeriod`, `@endPeriod`, `@relativeTo`, `@brief`, `@summary`, `@draftingTip`, `@codificationTip`, `@changed`, `@sortOrder` and others: 83 are declared, and `uslm-census.json` has the counts. The position attributes are replaced by `pos`, `count` and the colon steps. `@startPeriod` and `@endPeriod` become `effective` and `expires`.

## Elements of other documents

108 of the 249 elements do not occur in the corpus. About half of those are for amendment documents, the Federal Register, the Code of Federal Regulations and Senate drafting data. They are outside this format, and the corpus has no evidence on whether those documents need them.
