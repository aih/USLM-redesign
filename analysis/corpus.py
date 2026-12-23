"""The files the analysis reads, by group.

Set USLM_CORPUS to a directory holding these files (analysis/fetch.sh fills it):

    STATUTE-{n}.xml   Statutes at Large volumes, GPO's USLM
    usc{nn}.xml       US Code titles at release point 119-154, USLM 1
    usc{nn}-v2.xml    US Code titles, OLRC's USLM 2 samples
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("USLM_CORPUS", Path(__file__).resolve().parent.parent / "data"))

#: Volumes GPO's digitization vendor marked up from page images (volumes 1 to 116).
SCANNED = (1, 26, 49, 64, 72, 80, 94, 104, 110, 116)
#: Volumes GPO converted from its typesetting files (volumes 117 on).
CONVERTED = (124, 131, 136, 137)
CODE_V1 = ("05", "15", "18", "26", "42")
CODE_V2 = ("01", "16", "49")

GROUPS: dict[str, list[Path]] = {
    "statutes-scanned": [ROOT / f"STATUTE-{v}.xml" for v in SCANNED],
    "statutes-converted": [ROOT / f"STATUTE-{v}.xml" for v in CONVERTED],
    "code-uslm1": [ROOT / f"usc{t}.xml" for t in CODE_V1],
    "code-uslm2": [ROOT / f"usc{t}-v2.xml" for t in CODE_V2],
}
