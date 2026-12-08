"""Draw the full-text sample: unreviewed LLM decisions whose paper has a
usable cached full text, and copy those texts into a scratch cache.

Usage (with the Python of scholar's environment, SCHOLAR_CACHE_DIR set
to the scratch cache, which already holds a copy of unpaywall.pkl):

    SCHOLAR_CACHE_DIR=SCRATCH python sample_fulltext.py SESSIONS_DIR \
        REAL_PDF_DIR EXCLUDE_SAMPLE.json OUT_SAMPLE.json OUT_FULLTEXTS.json

For every decision with source "llm" and a wanted status, the cache
files of its paper are found as in ../copy_fulltexts.py and copied (only
when a text file exists among them); `cached_full_text` then judges the
copy. Papers in EXCLUDE_SAMPLE.json (the first sample) are left out.
From the papers with a usable text, PLAN's numbers are drawn with a
fixed seed, from a pool sorted by paper id.
"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from copy_fulltexts import candidate_keys, copy_key  # noqa: E402
from scholar.pdf import get_pdf_cache_dir  # noqa: E402
from scholar.scholar import Paper  # noqa: E402
from scholar.textsearch import cached_full_text  # noqa: E402

SEED = 20261208
# (session, kept, discarded); None takes every one there is.
PLAN = [
    ("insecure-code-newer-chain", None, 17),
    ("insecure-code-recent-fulltext", 7, 0),
]
OLD_FIELDS = (
    "status", "tags", "llm_reason", "llm_confidence", "llm_prompt_version",
    "llm_model", "llm_decided_at",
)


def has_text_file(keys, real: Path) -> bool:
    names = []
    for key in keys:
        names += [f"{key}.txt", f"{key}.europepmc.v1.txt", f"{key}.doi.json"]
    return any((real / name).exists() for name in names)


def main(sessions_dir, real_pdfs, exclude_path, out_sample, out_fulltexts):
    real = Path(real_pdfs)
    scratch = get_pdf_cache_dir()
    excluded = {
        p["paper_id"]
        for p in json.loads(Path(exclude_path).read_text())["papers"]
    }
    rng = random.Random(SEED)
    sample, fulltexts = [], []
    for session, kept_n, discarded_n in PLAN:
        data = json.loads((Path(sessions_dir) / f"{session}.json").read_text())
        for status, n in (("kept", kept_n), ("discarded", discarded_n)):
            if n == 0:
                continue
            pool = []
            for d in sorted(data["decisions"], key=lambda d: d["paper_id"]):
                if (d.get("source") != "llm" or d.get("status") != status
                        or d["paper_id"] in excluded):
                    continue
                keys = candidate_keys(d["paper"])
                if not has_text_file(keys, real):
                    continue
                copied = []
                for key in keys:
                    copied += copy_key(key, real, scratch)
                full = cached_full_text(Paper.from_dict(d["paper"]),
                                        pdf_sha256=False)
                if not full.usable:
                    print("not usable:", d["paper_id"], full.reason)
                    continue
                pool.append((d, full, copied))
            drawn = pool if n is None else rng.sample(pool, min(n, len(pool)))
            print(f"{session} {status}: {len(drawn)} of {len(pool)} usable")
            for d, full, copied in drawn:
                excluded.add(d["paper_id"])
                sample.append({
                    "session": session, "paper_id": d["paper_id"],
                    "title": d["paper"].get("title"),
                    "doi": d["paper"].get("doi"),
                    "has_abstract": bool(d["paper"].get("abstract")),
                    "pilot": False,
                    "old": {k: d.get(k) for k in OLD_FIELDS},
                })
                fulltexts.append({
                    "session": session, "paper_id": d["paper_id"],
                    "copied": copied, "usable": True, "reason": None,
                    "kind": "pdf" if full.pdf else "xml",
                    "pages": full.pages, "chars": len(full.text),
                    # The text file the tools read: the one whose content
                    # is the judged text (first, so make_judge copies it).
                    "text_files": sorted(
                        (str(scratch / c) for c in copied
                         if c.endswith(".txt")),
                        key=lambda f: Path(f).read_text(errors="replace")
                        != full.text,
                    ),
                })
    Path(out_sample).write_text(json.dumps({"seed": SEED, "papers": sample},
                                           indent=1))
    Path(out_fulltexts).write_text(json.dumps(fulltexts, indent=1))
    print(f"{len(sample)} papers")


if __name__ == "__main__":
    main(*sys.argv[1:6])
