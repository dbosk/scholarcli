"""Add a census 'sample' of the decided (human-verdict) papers to a Part B
scratch copy, so that `llm classify --second-screen --sample` selects them
and a withheld paper can be taken out of the list. Papers named in
argv[3:] are left out.

Usage: EVAL_WORK_DIR=<work dir> python add_sample.py SESSION_COPY.json SAMPLE_ID [PAPER_ID ...]

Reads and rewrites SESSION_COPY.json, which must lie under EVAL_WORK_DIR
(never a real session).  Expects the copy to hold 252 decided papers, as
the session of Part B did.
"""
import json, os, sys, hashlib
from datetime import datetime, timezone
from pathlib import Path
if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help") or not os.environ.get("EVAL_WORK_DIR"):
    sys.exit(__doc__)
path, sample_id, exclude = sys.argv[1], sys.argv[2], set(sys.argv[3:])
assert Path(path).resolve().is_relative_to(Path(os.environ["EVAL_WORK_DIR"]).resolve())
data = json.load(open(path))
decided = [d for d in data["decisions"] if d["status"] in ("kept", "discarded")]
assert len(decided) == 252
papers = [{"paper_id": d["paper_id"], "status": d["status"],
           "source": d["source"], "confidence": d.get("llm_confidence")}
          for d in decided if d["paper_id"] not in exclude]
assert len(papers) == 252 - len(exclude)
digest = hashlib.sha256(json.dumps(sorted(p["paper_id"] for p in decided)).encode()).hexdigest()[:16]
data.setdefault("llm_samples", []).append({
    "sample_id": sample_id, "seed": None,
    "drawn_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "criteria": {"statuses": ["kept", "discarded"], "min_confidence": None,
                 "population_sources": ["human", "llm_reviewed"],
                 "note": "eval-gemma4: hand-made census of the human verdicts"},
    "sessions": [data["name"]], "population": 252,
    "population_digest": digest, "size": len(papers), "papers": papers,
    "session_files": [path.rsplit("/", 1)[1]],
})
open(path, "w").write(json.dumps(data, indent=2, ensure_ascii=False))
print("added", sample_id, len(papers), "papers")
