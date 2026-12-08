"""Add the user's review list to the hard sample.

Usage (with the Python of scholar's environment, SCHOLAR_CACHE_DIR set
to the hard sample's scratch cache):

    SCHOLAR_CACHE_DIR=SCRATCH python add_review_list.py SAMPLE.json \
        FULLTEXTS.json LIVE_SESSION.json BACKUP.json.gz REAL_PDF_DIR \
        REFERENCE.json

The list: 12 papers of insecure-code-recent-fulltext (5 already in the
sample as user-decided). For the papers an agent re-decided after reading the
full text (AGENT_READ), arm A is the classifier's decision before that,
taken from the backup made just before the agent read them; the agent's
decision goes to AGENT_REFERENCE.json (a second reference, not gold). For the
others, arm A is the live stored decision. Papers already in the sample
only get the group "review-list".
"""

import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from copy_fulltexts import candidate_keys, copy_key  # noqa: E402
from scholar.pdf import get_pdf_cache_dir  # noqa: E402
from scholar.scholar import Paper  # noqa: E402
from scholar.textsearch import cached_full_text  # noqa: E402

SESSION = "insecure-code-recent-fulltext"
LIST = [
    "doi:10.48550/arxiv.2607.14340", "doi:10.48550/arxiv.2611.28436",
    "doi:10.1007/978-3-032-45753-0_9", "doi:10.48550/arxiv.2611.01181",
    "doi:10.48550/arxiv.2610.38977",
    "doi:10.5281/zenodo.22994584", "doi:10.48550/arxiv.2611.25339",
    "doi:10.5281/zenodo.24374714",
    "doi:10.5281/zenodo.24169185", "doi:10.48550/arxiv.2609.07754",
    "doi:10.48550/arxiv.2608.11234", "doi:10.48550/arxiv.2610.31388",
]
AGENT_READ = {"doi:10.5281/zenodo.22994584", "doi:10.48550/arxiv.2611.25339",
              "doi:10.5281/zenodo.24374714"}


def main(sample_path, fulltexts_path, live_path, backup_path, real_pdfs,
         reference_path):
    sample = json.loads(Path(sample_path).read_text())
    fulltexts = json.loads(Path(fulltexts_path).read_text())
    live = {d["paper_id"]: d
            for d in json.loads(Path(live_path).read_text())["decisions"]}
    with gzip.open(backup_path) as f:
        backup = {d["paper_id"]: d for d in json.load(f)["decisions"]
                  if d["paper_id"] in AGENT_READ}
    present = {p["paper_id"]: p for p in sample["papers"]}
    scratch = get_pdf_cache_dir()
    reference = {}
    for paper_id in LIST:
        if paper_id in present:
            groups = set(present[paper_id]["groups"]) | {"review-list"}
            present[paper_id]["groups"] = sorted(groups)
            continue
        now = live[paper_id]
        old = backup[paper_id] if paper_id in AGENT_READ else now
        if paper_id in AGENT_READ:
            reference[paper_id] = {
                "status": now["status"], "tags": now["tags"],
                "source": now["source"], "reason": now.get("agent_reason"),
                "note": "agent's decision after reading the full text",
            }
        copied = []
        for key in candidate_keys(now["paper"]):
            copied += copy_key(key, Path(real_pdfs), scratch)
        full = cached_full_text(Paper.from_dict(now["paper"]),
                                pdf_sha256=False)
        sample["papers"].append({
            "session": SESSION, "paper_id": paper_id,
            "title": now["paper"].get("title"), "doi": now["paper"].get("doi"),
            "has_abstract": bool(now["paper"].get("abstract")),
            "pilot": False,
            "groups": ["review-list"]
            + (["agent-read"] if paper_id in AGENT_READ else []),
            "old": {
                "status": old["status"], "tags": old["tags"],
                "source": old["source"], "reason": old.get("llm_reason"),
                "llm_reason": old.get("llm_reason"),
                "agent_reason": None,
                "llm_confidence": old.get("llm_confidence"),
                "llm_prompt_version": old.get("llm_prompt_version"),
                "from_backup": paper_id in AGENT_READ,
            },
        })
        fulltexts.append({
            "session": SESSION, "paper_id": paper_id, "copied": copied,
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
        print(paper_id, "text" if full.usable else f"no text ({full.reason})")
    Path(sample_path).write_text(json.dumps(sample, indent=1))
    Path(fulltexts_path).write_text(json.dumps(fulltexts, indent=1))
    Path(reference_path).write_text(json.dumps(reference, indent=1))
    print(len(sample["papers"]), "papers")


if __name__ == "__main__":
    main(*sys.argv[1:7])
