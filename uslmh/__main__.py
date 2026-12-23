"""Convert and check from the command line.

    python -m uslmh convert FILE.xml [--level IDENTIFIER] [--doc PATH] [-o OUT.xhtml]
    python -m uslmh back FILE.xhtml [-o OUT.xml]
    python -m uslmh check FILE.xhtml…
    python -m uslmh find FILE.xhtml PATH
    python -m uslmh read FILE.xhtml PATH      a provision with the lead-ins and closing text it is read with
    python -m uslmh stamp NEW.xhtml [--previous OLD.xhtml] [-o OUT.xhtml]     mark the levels with the release they date from
    python -m uslmh version FILE.xhtml PATH[@RELEASE]     the version of a provision a file has, or whether it had it at RELEASE
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from lxml import etree

from . import check as rules
from . import find, from_uslm, instructions, to_uslm, versions
from .names import U

SCHEMA = Path(__file__).resolve().parent.parent / "schema" / "uslm-h.rng"
PARSER = etree.XMLParser(huge_tree=True)


def convert(args) -> int:
    root = etree.parse(args.file, PARSER).getroot()
    el, doc = root, args.doc or root.get("identifier")
    if from_uslm.name(root) == "statutesAtLarge":
        sys.exit("give one law's file, or use analysis/make_examples.py for a law inside a volume")
    if args.level:
        el = next((e for e in root.iter("{*}*") if e.get("identifier") == args.level), None)
        if el is None:
            sys.exit(f"no element with identifier {args.level}")
    if not doc:
        meta = next(root.iter("{*}meta"))
        doc = f"/us/pl/{meta.findtext('{*}congress')}/{meta.findtext('{*}docNumber')}"
    article, unknown = from_uslm.convert(el, doc, guids=args.guids)
    if "/usc/" not in doc:
        instructions.annotate(article)
    title = root.findtext(".//{http://purl.org/dc/elements/1.1/}title") or args.level or doc
    css = "uscode.css" if "/usc/" in doc else "statutes.css"
    page = from_uslm.document(article, title, f"../css/{css}")
    for n, k in unknown.items():
        print(f"not in the converter's vocabulary, text kept: {n} ({k})", file=sys.stderr)
    write(page, args.out)
    return 0


def back(args) -> int:
    root = etree.parse(args.file, PARSER).getroot()
    write(to_uslm.document(article_of(root)), args.out)
    return 0


def article_of(root):
    return root if root.tag == U + "doc" else next(root.iter(U + "doc"))


def write(el, out: str | None) -> None:
    data = etree.tostring(el, encoding="utf-8")
    Path(out).write_bytes(data + b"\n") if out else sys.stdout.buffer.write(data + b"\n")


def check(args) -> int:
    rng = etree.RelaxNG(etree.parse(str(SCHEMA)))
    bad = 0
    for f in args.files:
        root = etree.parse(f, PARSER).getroot()
        problems = [] if rng.validate(root) else [f"line {e.line}: {e.message}" for e in list(rng.error_log)[:5]]
        problems += rules.check(root)
        bad += bool(problems)
        print(f"{f}: {'ok' if not problems else ''}")
        for p in problems:
            print("  " + p)
    return 1 if bad else 0


def show(args) -> int:
    hit = find.find(article_of(etree.parse(args.file, PARSER).getroot()), args.path)
    if hit is None:
        print("nothing at " + args.path, file=sys.stderr)
        return 1
    print(re.sub(r"\s+", " ", hit).strip())
    return 0


def read(args) -> int:
    lines = find.read(article_of(etree.parse(args.file, PARSER).getroot()), args.path)
    print("\n".join(lines) if lines else "nothing at " + args.path, file=sys.stdout if lines else sys.stderr)
    return 0 if lines else 1


def stamp(args) -> int:
    root = etree.parse(args.file, PARSER).getroot()
    old = article_of(etree.parse(args.previous, PARSER).getroot()) if args.previous else None
    for what, n in versions.stamp(article_of(root), old).items():
        print(f"{what}: {n}", file=sys.stderr)
    write(root, args.out)
    return 0


def version(args) -> int:
    doc = article_of(etree.parse(args.file, PARSER).getroot())
    path, release = versions.split(args.path)
    name = versions.version(doc, path)
    if name is None:
        print("nothing at " + args.path, file=sys.stderr)
        return 1
    if release is None:
        print(name)
        return 0
    held = versions.holds(doc, path, release)
    print({True: f"the same wording: {name}", False: f"another wording; this file has {name}",
           None: f"not known from this file, which covers {doc.get('history')} to {doc.get('release')}"}[held])
    return 0 if held else 1


def main() -> int:
    p = argparse.ArgumentParser(prog="uslmh", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(required=True)
    a = sub.add_parser("convert")
    a.add_argument("file")
    a.add_argument("--level")
    a.add_argument("--doc")
    a.add_argument("--guids", action="store_true", help="keep each level's USLM @id as data-guid")
    a.add_argument("-o", "--out")
    a.set_defaults(run=convert)
    a = sub.add_parser("back")
    a.add_argument("file")
    a.add_argument("-o", "--out")
    a.set_defaults(run=back)
    a = sub.add_parser("check")
    a.add_argument("files", nargs="+")
    a.set_defaults(run=check)
    a = sub.add_parser("find")
    a.add_argument("file")
    a.add_argument("path")
    a.set_defaults(run=show)
    a = sub.add_parser("read")
    a.add_argument("file")
    a.add_argument("path")
    a.set_defaults(run=read)
    a = sub.add_parser("stamp")
    a.add_argument("file")
    a.add_argument("--previous")
    a.add_argument("-o", "--out")
    a.set_defaults(run=stamp)
    a = sub.add_parser("version")
    a.add_argument("file")
    a.add_argument("path")
    a.set_defaults(run=version)
    args = p.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
