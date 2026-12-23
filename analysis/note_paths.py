"""Whether a heading names one note under a section of the Code: `s1396a:note(effective-date-of-1990-amendment)`.

    python analysis/note_paths.py            → analysis/results/note-paths.json
"""

from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

from lxml import etree

sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
from uslmh import from_uslm  # noqa: E402
from uslmh.find import note_heading, notes  # noqa: E402
from uslmh.ids import slug  # noqa: E402
from uslmh.names import U  # noqa: E402

HERE = Path(__file__).resolve().parent


def main() -> None:
    out = {}
    for f in ("usc05", "usc16", "usc18", "usc42"):
        c: collections.Counter = collections.Counter()
        root = etree.parse(str(HERE.parent / "data" / f"{f}.xml"), etree.XMLParser(huge_tree=True)).getroot()
        for s in from_uslm.sections(root):
            doc, _ = from_uslm.convert(s, root.get("identifier"))
            for sec in doc.iter(U + "section"):
                if not sec.get("id"):
                    continue
                names = collections.Counter(slug(note_heading(n)) for n in notes(sec))
                c["notes"] += sum(names.values())
                c["no heading"] += names.pop("", 0)
                c["heading names one note"] += sum(1 for n in names.values() if n == 1)
                c["heading repeated"] += sum(n for n in names.values() if n > 1)
        out[f] = dict(c)
    (HERE / "results" / "note-paths.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out)


if __name__ == "__main__":
    main()
