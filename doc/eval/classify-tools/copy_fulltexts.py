"""Copy the cached full texts of the sampled papers into a scratch cache.

Usage (with the Python of scholar's environment, and SCHOLAR_CACHE_DIR
set to the scratch cache, which already holds a copy of unpaywall.pkl):

    SCHOLAR_CACHE_DIR=SCRATCH python copy_fulltexts.py SAMPLE.json \
        SESSIONS_DIR REAL_PDF_DIR OUT.json

The real PDF directory is only read. Each paper's candidate cache keys
are those `scholar.pdf.cached_pdf_for` and
`scholar.europepmc.cached_full_text_xml` look at: the DOI's import key,
the key of the PDF link a cached Unpaywall answer names, the file a DOI
download record names, and the keys of the record's `pdf_url` and `url`.
Every file of the real directory named `<key>.*` is copied with its
times kept (the text of a PDF counts as current only when it is not
older than the PDF). Then `scholar.textsearch.cached_full_text` judges
the copy, as the tools will.
"""

import json
import shutil
import sys
from pathlib import Path

from scholar.pdf import (
    doi_download_record_path,
    doi_pdf_paths,
    get_cached_pdf_path,
    get_pdf_cache_dir,
    pdf_text_path,
)
from scholar.scholar import Paper
from scholar.textsearch import cached_full_text
from scholar.unpaywall import cached_pdf_link


def candidate_keys(paper: dict) -> list[str]:
    keys = []
    doi = paper.get("doi")
    if doi:
        keys += [p.stem for p in doi_pdf_paths(doi)]
        link = cached_pdf_link(doi)
        if link:
            keys.append(get_cached_pdf_path(link).stem)
        keys.append(doi_download_record_path(doi).name.split(".")[0])
    for link in (paper.get("pdf_url"), paper.get("url")):
        if link:
            keys.append(get_cached_pdf_path(link).stem)
    return list(dict.fromkeys(keys))


def copy_key(key: str, real: Path, scratch: Path) -> list[str]:
    copied = []
    for source in sorted(real.glob(f"{key}.*")):
        shutil.copy2(source, scratch / source.name)
        copied.append(source.name)
        if source.name.endswith(".doi.json"):
            try:
                named = json.loads(source.read_text())["file"]
            except (ValueError, KeyError):
                continue
            stem = Path(named).name.split(".")[0]
            if stem != key:
                copied += copy_key(stem, real, scratch)
    return copied


def main(sample_path, sessions_dir, real_pdfs, out_path):
    sample = json.loads(Path(sample_path).read_text())
    sessions = {}
    scratch = get_pdf_cache_dir()
    real = Path(real_pdfs)
    results = []
    for entry in sample["papers"]:
        name = entry["session"]
        if name not in sessions:
            data = json.loads((Path(sessions_dir) / f"{name}.json").read_text())
            sessions[name] = {d["paper_id"]: d for d in data["decisions"]}
        stored = sessions[name][entry["paper_id"]]["paper"]
        copied = []
        for key in candidate_keys(stored):
            copied += copy_key(key, real, scratch)
        paper = Paper.from_dict(stored)
        full = cached_full_text(paper, pdf_sha256=False)
        results.append(
            {
                "session": name,
                "paper_id": entry["paper_id"],
                "copied": copied,
                "usable": bool(full.usable),
                "reason": None if full.usable else full.reason,
                "detail": None if full.usable else full.detail,
                "kind": "pdf" if full.pdf else ("xml" if full.xml else None),
                "pages": full.pages,
                "chars": len(full.text) if full.usable else 0,
                "text_files": [
                    str(scratch / c) for c in copied if c.endswith(".txt")
                ],
            }
        )
        print(
            entry["paper_id"],
            "usable" if full.usable else f"unknown ({full.reason})",
            len(copied),
            "files",
        )
    Path(out_path).write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
