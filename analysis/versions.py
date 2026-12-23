"""What a GUID marks, and what `since` marks, over releases of the same titles.

    python analysis/versions.py            → analysis/results/versions.json

`data/releases/` has titles 5, 16, 18 and 42 at three release points (fetch.sh).
For each pair of releases the script compares `@id` and wording by `@identifier`,
then converts both to the XHTML form, stamps the later from the earlier
(uslmh/versions.py) and counts the lines of each file that differ.
"""

from __future__ import annotations

import collections
import datetime
import json
import re
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lxml import etree

sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
from uslmh import from_uslm, versions  # noqa: E402
from uslmh.names import law  # noqa: E402

HERE = Path(__file__).resolve().parent
RELEASES = HERE.parent / "data" / "releases"
TITLES = ("05", "16", "18", "42")
POINTS = ("119-99", "119-121", "119-154")
PARSER = etree.XMLParser(huge_tree=True)
SCHEMA = HERE.parent / "schema" / "uslm-h.rng"
GUID = re.compile(r"^(?:id|x)?([0-9a-f]{8}-[0-9a-f]{4}-([0-9])[0-9a-f]{3}-[0-9a-f]{4}-[0-9a-f]{12})$")


def path(title: str, release: str) -> Path:
    return RELEASES / f"usc{title}@{release}.xml"


def squash(el) -> str:
    return re.sub(r"\s+", "", "".join(el.itertext()))


def ids(root) -> dict:
    """What the file's `@id` values are on, and when they were made."""
    c: collections.Counter = collections.Counter()
    times = []
    for e in root.iter("{*}*"):
        if not e.get("id"):
            continue
        c["on an element with @identifier" if e.get("identifier") else "on an element without @identifier"] += 1
        m = GUID.match(e.get("id"))
        c[f"UUID version {m[2]}" if m else "other form"] += 1
        if m and m[2] == "1":
            times.append((uuid.UUID(m[1]).time - 0x01B21DD213814000) / 1e7)
    stamp = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat(timespec="seconds")  # noqa: E731
    return {**c, "different values": len({e.get("id") for e in root.iter("{*}*") if e.get("id")}),
            "first made": stamp(min(times)) if times else None, "last made": stamp(max(times)) if times else None,
            "file created": root.findtext(".//{http://purl.org/dc/terms/}created")}


def by_identifier(root) -> dict:
    out: dict = {}
    for e in root.iter("{*}*"):
        if e.get("identifier") and from_uslm.name(e) in from_uslm.KIND:
            out.setdefault(e.get("identifier"), []).append(e)
    return out


def lines_changed(a: bytes, b: bytes) -> int:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "a").write_bytes(a)
        (Path(d) / "b").write_bytes(b)
        out = subprocess.run(["diff", "--speed-large-files", f"{d}/a", f"{d}/b"], capture_output=True).stdout
    return sum(1 for x in out.splitlines() if x[:1] == b">")


def study(title: str) -> dict:
    out: dict = {"releases": {}, "steps": {}}
    raw, roots, docs = {}, {}, {}
    rng = etree.RelaxNG(etree.parse(str(SCHEMA)))
    old = None
    for r in POINTS:
        raw[r] = path(title, r).read_bytes()
        root = roots[r] = etree.fromstring(raw[r], PARSER)
        doc, _ = from_uslm.convert(root, root.get("identifier"))
        assert doc.get("release") == r, doc.get("release")
        page = from_uslm.document(doc, title)
        counts = versions.stamp(doc, old)
        docs[r] = etree.tostring(page, encoding="utf-8")
        out["releases"][r] = {
            "ids": ids(root), "bytes USLM": len(raw[r]), "bytes XHTML": len(docs[r]),
            "bytes of since and was": len(docs[r]) - len(re.sub(rb' (?:since|was)="[^"]*"', b"", docs[r])),
            "since attributes": sum(1 for e in doc.iter() if e.get("since")), "valid": rng.validate(page),
        }
        if old is not None:
            before = old.get("release")
            a, b = by_identifier(roots[before]), by_identifier(root)
            c: collections.Counter = collections.Counter()
            for k in a.keys() & b.keys():
                x, y = a[k][0], b[k][0]
                kind = "sections" if from_uslm.name(x) == "section" else "all levels"
                same = squash(x) == squash(y)
                for g in {kind, "all levels"}:
                    c[f"{g}: in both"] += 1
                    c[f"{g}: same words"] += same
                    c[f"{g}: same @id"] += x.get("id") == y.get("id")
                    c[f"{g}: same words, same @id"] += same and x.get("id") == y.get("id")
            dates = versions.since(doc)
            latest: dict = {}
            for lv in doc.iter():
                if versions.is_level(lv) and lv.get("id"):
                    at = dates[lv.get("id")] if lv.get("id") in dates else None
                    s = lv if law(lv) == "section" else next(lv.iterancestors("{*}uslm-section"), None)
                    if at and s is not None and s.get("id"):
                        latest.setdefault(s.get("id"), set()).add(at)
            out["steps"][f"{before} to {r}"] = {
                **c, "identifiers gone": len(a.keys() - b.keys()), "identifiers new": len(b.keys() - a.keys()),
                "levels stamped": counts,
                "sections whose wording dates from this release": sorted(k for k, v in latest.items() if r in v),
                "notes or credits that date from this release":
                    sum(1 for e in doc.iter() if law(e) in versions.APART and e.get("since") == r),
                "was": [f"{e.get('id')} was {e.get('was')}" for e in doc.iter() if (e.get("was") or "").endswith("@" + before)][:40],
                "lines in the later USLM file": raw[r].count(b"\n"), "USLM lines that differ": lines_changed(raw[before], raw[r]),
                "lines in the later XHTML file": docs[r].count(b"\n"), "XHTML lines that differ": lines_changed(docs[before], docs[r]),
            }
        old = doc
    return out


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        out = dict(zip(TITLES, pool.map(study, TITLES)))
    (HERE / "results" / "versions.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=1, ensure_ascii=False)[:200])


if __name__ == "__main__":
    main()
