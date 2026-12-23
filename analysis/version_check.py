"""Check the sections `since` marks against the USLM files themselves.

    python analysis/version_check.py       → analysis/results/version-check.json

Reads the words of each section in `data/releases/` without its notes, source
credit, tables of contents and footnotes, compares each release with the one
before, and lists where the answer differs from analysis/results/versions.json.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
RELEASES = HERE.parent / "data" / "releases"
POINTS = ("119-99", "119-121", "119-154")
APART = {"note", "notes", "sourceCredit", "toc", "footnote"}


def words(el) -> str:
    if etree.QName(el).localname in APART or "footnoteRef" in (el.get("class") or ""):
        return ""
    return (el.text or "") + "".join((words(c) if isinstance(c.tag, str) else "") + (c.tail or "") for c in el)


def sections(title: str, release: str) -> dict[str, str]:
    out: dict = {}
    for _, e in etree.iterparse(str(RELEASES / f"usc{title}@{release}.xml"), huge_tree=True, tag="{*}section"):
        if e.get("identifier"):
            path = re.sub("[–—]", "-", e.get("identifier").split("/")[-1]).replace("...", ".to.")
            out.setdefault(path, re.sub(r"\s", "", words(e)))
    return out


def study(title: str) -> dict:
    stamped = json.loads((HERE / "results" / "versions.json").read_text())[title]["steps"]
    files = [sections(title, r) for r in POINTS]
    out = {}
    for (r, a), (s, b) in zip(zip(POINTS, files), list(zip(POINTS, files))[1:]):
        changed = {i for i in b if a.get(i) != b[i]}
        marked = set(stamped[f"{r} to {s}"]["sections whose wording dates from this release"])
        out[f"{r} to {s}"] = {"changed or new in USLM": len(changed), "marked by since": len(marked),
                              "not marked": sorted(changed - marked), "marked in error": sorted(marked - changed)}
    return out


def main() -> None:
    titles = ("05", "16", "18", "42")
    with ProcessPoolExecutor(4) as pool:
        out = dict(zip(titles, pool.map(study, titles)))
    text = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    (HERE / "results" / "version-check.json").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
