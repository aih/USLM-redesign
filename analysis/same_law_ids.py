"""The `@id` values of one enacted law in the two files GPO publishes it in.

    python analysis/same_law_ids.py VOLUME.xml PLAW.xml…    → analysis/results/same-law-ids.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from lxml import etree

PARSER = etree.XMLParser(huge_tree=True)


def number(law) -> str:
    meta = next(law.iter("{*}meta"))
    return f"{meta.findtext('{*}congress')}-{meta.findtext('{*}docNumber')}"


def sections(law) -> list[str]:
    return [re.sub(r"\s+", "", "".join(s.itertext())) for s in law.iter("{*}section")]


def main() -> None:
    volume = {number(law): law for law in etree.parse(sys.argv[1], PARSER).getroot().iter("{*}pLaw")}
    out = {}
    for f in sys.argv[2:]:
        alone = etree.parse(f, PARSER).getroot()
        printed = volume[number(alone)]
        a, b = ({e.get("id") for e in x.iter("{*}*") if e.get("id")} for x in (printed, alone))
        s, t = sections(printed), sections(alone)
        out[f"Pub. L. {number(alone)}"] = {
            "ids in the volume": len(a), "ids in the slip law": len(b), "ids in both": len(a & b),
            "sections in the volume": len(s), "sections in the slip law": len(t),
            "sections with the same words": sum(x == y for x, y in zip(s, t)),
        }
    path = Path(__file__).resolve().parent / "results" / "same-law-ids.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    main()
