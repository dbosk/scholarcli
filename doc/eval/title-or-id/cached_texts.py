"""The records of a user's sessions, read only, and a cache to borrow."""

import json
import os
import shutil
import tempfile
from pathlib import Path

DECISIONS = '  "decisions": ['


def stored_papers(session: Path):
    """The `paper` of each decision of a session file, one at a time.

    Sessions are written with an indent of two, and one of them may be
    larger than the memory, so the list of decisions is read by its lines:
    a decision begins at `    {` and ends at `    }`.
    """
    with open(session, encoding="utf-8") as lines:
        for line in lines:
            if line.startswith(DECISIONS):
                break
        held = []
        for line in lines:
            if line.startswith("  ]"):
                return
            held.append(line)
            if line.rstrip().rstrip(",") == "    }":
                yield json.loads("".join(held).rstrip().rstrip(","))["paper"]
                held = []


def borrow_cache(cache: Path) -> Path:
    """A cache directory of our own that reads the PDFs of `cache`.

    It holds a link to the PDFs and a copy of the answers of Unpaywall,
    which name PDFs by their links, so that nothing is written in `cache`.
    The caller removes it.
    """
    own = Path(tempfile.mkdtemp(prefix="title-or-id-"))
    (own / "pdfs").symlink_to((cache / "pdfs").resolve())
    if (cache / "unpaywall.sqlite").exists():
        shutil.copyfile(cache / "unpaywall.sqlite", own / "unpaywall.sqlite")
    os.environ["SCHOLAR_CACHE_DIR"] = str(own)
    os.environ["SCHOLAR_DATA_DIR"] = str(own / "data")
    return own
