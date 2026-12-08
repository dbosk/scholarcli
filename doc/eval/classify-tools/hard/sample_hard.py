"""Draw the hard sample: papers the user decided, and papers whose stored
reason calls them borderline; copy their cached full texts.

Usage (with the Python of scholar's environment, SCHOLAR_CACHE_DIR set
to the scratch cache, which already holds a copy of unpaywall.pkl):

    SCHOLAR_CACHE_DIR=SCRATCH python sample_hard.py SESSIONS_DIR \
        REAL_PDF_DIR OUT_SAMPLE.json OUT_FULLTEXTS.json OUT_USER_DECISIONS.json

1. User-decided: decisions with source human or llm_reviewed (not pending) in
   USER_SESSION. Their stored decision is arm A (the user has still to double-check them: no gold).
2. Borderline: non-pending decisions in SESSIONS whose llm_reason or
   agent_reason matches BORDERLINE.
A paper found in several sessions is kept once: as user-decided if it is,
else in the first session of PREFERRED that has it. Arm A's reason is
the agent's reason for an agent decision, the classifier's for an LLM
one, and for a human's or confirmed one the agent's if any, else the
classifier's (the human wrote none).
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from copy_fulltexts import candidate_keys, copy_key  # noqa: E402
from scholar.pdf import get_pdf_cache_dir  # noqa: E402
from scholar.scholar import Paper  # noqa: E402
from scholar.textsearch import cached_full_text  # noqa: E402

USER_SESSION = "insecure-code-recent-fulltext"
USER_SOURCES = ("human", "llm_reviewed")
SESSIONS = ("insecure-code", "insecure-code-recent-fulltext",
            "insecure-code-newer", "insecure-code-newer-chain")
# For a paper in several sessions: the smaller session with the closer
# research context first.
PREFERRED = ("insecure-code-recent-fulltext", "insecure-code-newer-chain",
             "insecure-code-newer", "insecure-code")
BORDERLINE = re.compile(
    r"borderline|close call|hard to (say|tell|decide)|unclear whether|"
    r"ask(ed)? the (author|user)|author decid|user decid",
    re.IGNORECASE,
)


def a_reason(d: dict) -> str | None:
    if d.get("source") == "agent":
        return d.get("agent_reason")
    if d.get("source") == "llm":
        return d.get("llm_reason")
    return d.get("agent_reason") or d.get("llm_reason")


def main(sessions_dir, real_pdfs, out_sample, out_fulltexts, out_user):
    real = Path(real_pdfs)
    scratch = get_pdf_cache_dir()
    found = {}  # paper id -> {session: (decision, groups)}
    for session in SESSIONS:
        data = json.loads((Path(sessions_dir) / f"{session}.json").read_text())
        for d in data["decisions"]:
            if d.get("status") == "pending":
                continue
            groups = []
            if session == USER_SESSION and d.get("source") in USER_SOURCES:
                groups.append("user-decided")
            text = " | ".join(
                str(d.get(k) or "") for k in ("llm_reason", "agent_reason")
            )
            if BORDERLINE.search(text):
                groups.append("borderline")
            if groups:
                found.setdefault(d["paper_id"], {})[session] = (d, groups)
    sample, fulltexts, user, duplicates = [], [], {}, []
    for paper_id in sorted(found):
        places = found[paper_id]
        session = next(s for s in PREFERRED if s in places)
        d, groups = places[session]
        groups = sorted({g for _, gs in places.values() for g in gs})
        if len(places) > 1:
            duplicates.append({"paper_id": paper_id, "kept_in": session,
                               "also_in": sorted(set(places) - {session})})
        keys = candidate_keys(d["paper"])
        copied = []
        for key in keys:
            copied += copy_key(key, real, scratch)
        full = cached_full_text(Paper.from_dict(d["paper"]), pdf_sha256=False)
        sample.append({
            "session": session, "paper_id": paper_id,
            "title": d["paper"].get("title"), "doi": d["paper"].get("doi"),
            "has_abstract": bool(d["paper"].get("abstract")),
            "pilot": False, "groups": groups,
            "old": {
                "status": d.get("status"), "tags": d.get("tags"),
                "source": d.get("source"), "reason": a_reason(d),
                "llm_reason": d.get("llm_reason"),
                "agent_reason": d.get("agent_reason"),
                "llm_confidence": d.get("llm_confidence"),
                "llm_prompt_version": d.get("llm_prompt_version"),
            },
        })
        fulltexts.append({
            "session": session, "paper_id": paper_id, "copied": copied,
            "usable": bool(full.usable),
            "reason": None if full.usable else full.reason,
            "kind": ("pdf" if full.pdf else "xml" if full.xml else None),
            "pages": full.pages,
            "chars": len(full.text) if full.usable else 0,
            "text_files": sorted(
                (str(scratch / c) for c in copied if c.endswith(".txt")),
                key=lambda f: not full.usable
                or Path(f).read_text(errors="replace") != full.text,
            ),
        })
        if "user-decided" in groups:
            user[paper_id] = {"status": d.get("status"), "tags": d.get("tags"),
                              "source": d.get("source"), "session": session}
        print(session, d.get("source"), d.get("status"), ",".join(groups),
              paper_id, "text" if full.usable else f"no text ({full.reason})")
    Path(out_sample).write_text(json.dumps(
        {"seed": None, "duplicates": duplicates, "papers": sample}, indent=1))
    Path(out_fulltexts).write_text(json.dumps(fulltexts, indent=1))
    Path(out_user).write_text(json.dumps(user, indent=1))
    print(f"{len(sample)} papers; duplicates: {duplicates}")


if __name__ == "__main__":
    main(*sys.argv[1:6])
