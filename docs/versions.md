# Versions and identifiers

This page is about how the format marks versions of a provision, and whether the GUIDs in USLM's `@id` are needed for that. [spec.md](spec.md#versions) describes the attributes.

**A version needs a unique marker, and version 0.2 of this draft had none.** The published GUID marks each time a title's file is generated. It changes on every provision, amended or not, and does not say what changed or when. The format now names a version by its path and the release its wording dates from: `/us/usc/t16/s2206@119-121`. USLM's GUID can be kept beside it.

## What an identifier has to do

| Question | Example | Needs |
|---|---|---|
| Which provision? | 42 U.S.C. 1983 | a name that stays the same when the words change |
| Which version of it? | section 1983 as of a release or a date | a name that changes when the words change |
| Is this the same provision under a new number? | 16 U.S.C. 159a, now 430ww–1 | a link from the new number to the old |

## What USLM says about `@id`

The USLM 2.1.0 schema (`uslm-components-2.1.0.xsd`) defines `@id` for the third question. It is to be “immutable”, to survive renumbering, and to be “a good identity with which to associate external information to the item”. An item keeps its `@id` as it is amended.

For the second question the schema has `@startPeriod` and `@endPeriod`, the dates a version applies to. No file in the corpus uses them.

## What the published files do

Titles 5, 16, 18 and 42 were compared at release points 119-99, 119-121 and 119-154 ([`versions.json`](../analysis/results/versions.json)).

| Title | From | To | Sections in both | With the same words, notes included | With the same `@id` |
|---|---|---|--:|--:|--:|
| 5 | 119-99 | 119-121 | 1,161 | 1,094 | 0 |
| 16 | 119-99 | 119-121 | 5,095 | 5,089 | 0 |
| 18 | 119-99 | 119-121 | 1,399 | 1,398 | 0 |
| 42 | 119-99 | 119-121 | 8,465 | 8,392 | 0 |
| 5 | 119-121 | 119-154 | 1,161 | 1,161 | 1,161 |
| 16 | 119-121 | 119-154 | 5,093 | 5,088 | 0 |
| 18 | 119-121 | 119-154 | 1,399 | 1,399 | 1,399 |
| 42 | 119-121 | 119-154 | 8,482 | 8,468 | 0 |

- When a title's file is generated again, every `@id` in it is new. From 119-99 to 119-121, 15,973 of 16,120 sections kept the same words and none kept its `@id`.
- When no law affects a title, its file is published again as it was, with the same GUIDs. One GUID then belongs to two release points, as in titles 5 and 18 at 119-121 and 119-154.
- About 99% of the GUIDs in each file are UUIDs of version 1, which hold the time they were made. Those of title 18 at 119-154 were made between 13:10:32 and 13:10:34 UTC on September 21, 2026. The file gives 09:10:27, Eastern time, as its time of creation.
- 16 U.S.C. 159a became 430ww–1 between 119-121 and 119-154, with the same words. Its GUID did not carry over.

Enacted laws are not amended in place, and their GUIDs differ from one publication to another. Public Laws 118-1, 118-22 and 118-34 are each in the volume file and in a file of their own. All 38 sections have the same words in both, and no `@id` is in both ([`same-law-ids.json`](../analysis/results/same-law-ids.json)).

A GUID therefore points without ambiguity to one provision in one generated file. That is a use: a citation to a GUID can be looked up by anyone who has kept that file, or an index of it. It does not say whether two copies have the same words, which is earlier, what law made the change, or what the provision was before.

## How often the words change

The [version data of aih/uscode-redesign](https://github.com/aih/uscode-redesign/blob/main/docs/verification/version-changes.json) covers all titles from 2013 to 2026. Its files have 423,800 changes from one stored version of a section to the next, GUIDs left out.

| What changed | Changes | Share |
|---|--:|--:|
| The words of the law | 32,893 | 7.8% |
| Notes only | 72,469 | 17.1% |
| Markup only | 318,438 | 75.1% |

The text, the notes and the markup have to be told apart for a version marker to mean an amendment.

## The design

- **`release` on the document** is the release point the file is. It comes from `docPublicationName`.
- **`since` on a level** is the release in which its own wording last changed. A level without it has the value of the level around it, so an amendment to one paragraph adds one attribute.
- **The name of a version** is the path, `@`, and the latest `since` in the provision. It is unique, it is the same in each later release until the words change, and it can be read and sorted.
- **`was`** gives the path and release a provision had before it was renumbered: `<uslm-section id="s430ww-1" since="119-154" was="s159a@119-121">`.
- **Notes and source credits** have a `since` of their own.
- **`effective` and `expires`** hold the dates a version is in effect, for text enacted for a later date.
- **The change itself** is the `uslm-op` in the amending law, with its target. The source credit lists the laws.
- **`data-guid`** keeps the USLM `@id`, with `python -m uslmh convert --guids`.

One file answers for earlier releases too. If section 1983 has no `since` and the document's `history` is 119-99, its wording is the wording at every release from 119-99 on.

### In a repository of files

Without GUIDs, a file for each title at each release can be compared line by line. These are the lines of the later file that differ from the earlier:

| Title | Step | USLM | USLM-H |
|---|---|--:|--:|
| 5 | 119-99 to 119-121 | 21,979 | 218 |
| 16 | 119-99 to 119-121 | 52,264 | 412 |
| 18 | 119-99 to 119-121 | 17,409 | 71 |
| 42 | 119-99 to 119-121 | 159,202 | 7,333 |
| 16 | 119-121 to 119-154 | 52,683 | 2,702 |
| 42 | 119-121 to 119-154 | 156,529 | 494 |

## Test

The four titles were converted at each release and marked with `uslmh stamp`.

| Title | Step | Sections with new wording | Marked by `since` |
|---|---|--:|--:|
| 5 | both | 0 | 0 |
| 18 | both | 0 | 0 |
| 16 | 119-99 to 119-121 | 8 | 8 |
| 16 | 119-121 to 119-154 | 14 | 14 |
| 42 | 119-99 to 119-121 | 67 | 67 |
| 42 | 119-121 to 119-154 | 3 | 3 |

The second column was read from the USLM files by a separate script. The two lists have the same sections ([`version-check.json`](../analysis/results/version-check.json)).

In title 42 at 119-154, `since` and `was` take 10 KB of 84 MB. The GUIDs of the USLM file take 8.7 MB of 114 MB.

## Alternatives

| Marker | Changes when the words change | Same when they do not | Shows order | Follows a renumbering |
|---|---|---|---|---|
| **Path and `since` (proposed)** | yes | yes | yes | by `was` |
| GUID as published | yes | no | no | no |
| GUID as the schema defines it, kept for the life of an item | no; needs a date beside it | yes | no | yes |
| Hash of the words | yes | yes | no | no |

A GUID kept for the life of an item would do the work of `was` without a chain of links. It needs the publisher to assign it once and carry it forward. If that happens, `data-guid` can hold it.

A hash can be computed from the text at any time, so it is not stored. `uslmh stamp` compares hashes.

## Notes under a section

In USLM a note has a GUID and no `@identifier`, so the GUID is its only name. The format adds `:note(…)` with the note's heading: `/us/usc/t42/s1983:note(short-title)`. In titles 5, 16, 18 and 42 the heading names one note in its section for 53,342 of 57,244 notes. Another 221 share a heading with a note beside them, and 3,681 have no heading ([`note-paths.json`](../analysis/results/note-paths.json)). Those need an `id` from the publisher to be cited one at a time.

## Limits

- `since` is as fine as the releases compared. A release point can take in several laws.
- `history` starts at the first file compared. To give the release of every older change, the chain has to begin with the first release, of 2013.
- `was` is written when the words are the same under the new number. Of 16 U.S.C. 159a to 159g, now 430ww–1 to 430ww–7, four sections are linked whole and two by their subsections. The words of 430ww–3 changed too, and it is not linked.
- A section can change its meaning because a definition elsewhere changes. `since` does not show that.
- `effective` and `expires` are in the schema and are not filled by the converter.
- A date in a path (`@2013-05-02`) needs a table of release dates.
