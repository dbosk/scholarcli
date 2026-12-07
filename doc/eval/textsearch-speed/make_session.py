"""Build a synthetic session with cached PDFs and texts (#521).

Run with SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR set to scratch dirs: it
writes the session `synth` and the PDFs, import records, download
records and texts there, and makes no request.  Seeded, so a run with
the same arguments gives the same session.  It refuses to run unless
both variables are set; importing it (as `bench_text.py` does) only
defines the text generators.  The figures of #521 used
`make_session.py 3000 0.5 12`.

Usage: make_session.py N_RECORDS SHARE_WITH_TEXT PDF_PAGES [PDF_MB]

With PDF_MB, each PDF is padded to about that many megabytes with a
stream object of random bytes that no page uses, the way the images and
fonts of a real paper make it megabytes long.  PDFium still opens it and
counts its pages; the random bytes cost the same to read and hash as any
other bytes.  The padded figures of #521 used `... 1000 0.5 12 3`.
"""
import os
import random
import sys
import tempfile
from datetime import datetime
from pathlib import Path

rng = random.Random(521)
PADDING = random.Random(5210)  # apart, so the texts stay the same

WORDS = ("model code students program tests evaluation large language "
         "security vulnerability analysis prompt generation results "
         "study participants teaching course feedback error static "
         "dynamic tool approach method data set benchmark accuracy").split()
ODD = ["eﬃcient", "naïve", "café", "–", "—", "“quoted”", "réseau",
       "ﬁgure", "Müller", "co­operation", "x²"]
NAMES = ["GPT-4", "gpt-4o", "Opus 4.8", "Llama-2-7b-chat", "Codex", "o1"]


def sentence():
    words = [rng.choice(WORDS) for _ in range(rng.randint(8, 18))]
    if rng.random() < 0.15:
        words.insert(rng.randrange(len(words)), rng.choice(ODD))
    return " ".join(words).capitalize() + "."


def full_text(title, pages, name):
    out = []
    for page in range(pages):
        lines = [title, "A. Author, B. Author", ""] if page == 0 else []
        while sum(len(line) + 1 for line in lines) < 5500:
            line = " ".join(sentence() for _ in range(2))
            if name and rng.random() < 0.01:
                line += f" We used {name} in the experiment."
            lines.append(line[:95])
            if rng.random() < 0.05:
                lines.append("re-")
        lines.append(f"Journal of Things {page + 1}")
        out.append("\n".join(lines) + "\n\f")
    out.append("References\n" + "\n".join(
        f"[{i}] A. Author. {sentence()}" for i in range(40)) + "\n\f")
    return "".join(out)


def pdf_bytes(pages, tag, pdf_mb=0.0):
    """A real PDF of `pages` pages, each with some text, as make_pdf."""
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(pages)).encode()
    objects.append(b"<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, pages))
    font = 3 + 2 * pages
    for i in range(pages):
        lines = [f"{tag} page {i}".encode()] + [
            sentence().encode("ascii", "replace")[:80] for _ in range(45)]
        content = b"BT /F1 9 Tf 20 780 Td " + b" 0 -11 Td ".join(
            b"(%s) Tj" % line.replace(b"(", b"").replace(b")", b"")
            for line in lines) + b" ET"
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Contents %d 0 R /Resources << /Font << /F1 %d 0 R >> >> >>"
            % (4 + 2 * i, font))
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream"
                       % (len(content), content))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    padding = int(pdf_mb * 1024 * 1024)
    if padding:
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream"
                       % (padding, PADDING.randbytes(padding)))
    data = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    data += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    data += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, xref)
    return data


def main():
    if not (os.environ.get("SCHOLAR_CACHE_DIR")
            and os.environ.get("SCHOLAR_DATA_DIR")):
        sys.exit("Set SCHOLAR_CACHE_DIR and SCHOLAR_DATA_DIR to scratch "
                 "directories first: this script must not touch the real "
                 "cache and sessions.")
    from scholar.pdf import (
        get_cached_pdf_path, import_pdf, pdf_text_path, record_doi_download,
    )
    from scholar.review import (
        DecisionStatus, ReviewDecision, ReviewSession, save_session,
    )
    from scholar.scholar import Paper

    n = int(sys.argv[1])
    share = float(sys.argv[2])
    pdf_pages = int(sys.argv[3])
    pdf_mb = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    held = Path(tempfile.mkdtemp())
    decisions = []
    sources = {"import": 0, "url": 0, "download": 0, "none": 0}
    for i in range(n):
        title = " ".join(rng.choice(WORDS) for _ in range(rng.randint(5, 11)))
        title = title.capitalize() + f" {i}"
        doi = f"10.5555/synth-{i}"
        url = f"https://pdf.example/{i}.pdf"
        name = rng.choice(NAMES) if rng.random() < 0.3 else None
        abstract = " ".join(sentence() for _ in range(6))
        if name and rng.random() < 0.3:
            abstract += f" We evaluate {name}."
        if rng.random() < share:
            kind = ("import", "url", "download")[i % 3]
            data = pdf_bytes(pdf_pages, f"r{i}", pdf_mb)
            if kind == "import":
                source = held / f"{i}.pdf"
                source.write_bytes(data)
                pdf = import_pdf(source, doi=doi).path
                source.unlink()
            elif kind == "url":
                pdf = get_cached_pdf_path(url)
                pdf.write_bytes(data)
            else:
                via = f"https://s2.example/{i}.pdf"
                pdf = get_cached_pdf_path(via)
                pdf.write_bytes(data)
                record_doi_download(doi, pdf, "s2", via)
            pdf_text_path(pdf).write_text(
                full_text(title, rng.randint(9, 16), name), encoding="utf-8")
            sources[kind] += 1
        else:
            sources["none"] += 1
        decisions.append(ReviewDecision(
            paper=Paper(title=title, authors=["A. Author"], doi=doi,
                        abstract=abstract, pdf_url=url),
            provider="openalex",
            status=(DecisionStatus.KEPT if i % 20 == 0
                    else DecisionStatus.PENDING)))
    session = ReviewSession(query="q", providers=["openalex"],
                            timestamp=datetime(2026, 12, 6), name="synth")
    session.decisions = decisions
    save_session(session)
    print(sources)


if __name__ == "__main__":
    main()
