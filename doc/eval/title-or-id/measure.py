"""How many cached texts are refused for their title, and what an id settles.

    python doc/eval/title-or-id/measure.py CACHE SESSIONS [--largest MB]
                                           [--found FILE] [--sample N]

CACHE is scholar's cache directory and SESSIONS its `review_sessions`; both
are only read. Every record of the sessions that has a cached text is judged
twice by `scholar.textsearch.judge_full_text`: by its title alone, as before
issue 944, and by its title and the ids on the first page. Prints counts, also
of what the rule leaves alone: texts with the title whose first page has the
DOI of another work alone on a line, and texts still refused whose arXiv stamp
is that of the link in the record's `pdf_url`.

`--largest MB` leaves out the sessions above that size. `--found FILE` keeps
the records found, with their titles, in FILE, and reads them from there when
it exists, since to find them takes most of the time; the file is as private
as the sessions. `--sample N` shows N of the texts that only the ids or the
letters of the title let in, drawn with a fixed seed: the stored title and the
beginning of the first page, to be looked at. `--chance N` asks, instead of
all that, how often the second sign that a DOI needs is there by chance: of N
records drawn with a fixed seed, and the first pages of other texts that name
an author of theirs. It prints counts alone.
"""

import argparse
import json
import random
import shutil
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from cached_texts import borrow_cache, stored_papers

FIELDS = ("title", "authors", "doi", "url", "pdf_url", "published_versions",
          "newer_versions", "preprint_versions")


def with_a_text(sessions: Path, cache: Path, largest: float | None):
    """The records of `sessions` with a cached text, each once: its fields
    in `FIELDS`, the text's file name and whether the text has pages."""
    from scholar import pdf, textsearch
    from scholar.unpaywall import cached_pdf_link

    names = {path.name for path in (cache / "pdfs").iterdir()}

    def found(source, *_, paged, **__):
        """In place of `judged_cached_text`: which text it would judge."""
        text = pdf.pdf_text_path(source)
        return SimpleNamespace(
            usable=True, paged=paged, fetched=None,
            text=text.name if pdf.text_is_current(text, source) else None)

    def may_have(doi, url, page_url=None) -> bool:
        """Whether a file is cached for the work: a look at the names of
        the directory, which on a slow drive is quicker than at each file."""
        files = [pdf.get_cached_pdf_path(u) for u in (url, page_url) if u]
        if isinstance(doi, str) and doi.strip():
            files += [*pdf.doi_pdf_paths(doi), pdf.europepmc_xml_path(doi),
                      pdf.doi_download_record_path(doi)]
            if link := cached_pdf_link(doi):
                files.append(pdf.get_cached_pdf_path(link))
        return any(file.name in names for file in files)

    textsearch.judged_cached_text = found
    seen = set()
    for session in sorted(sessions.glob("*.json")):
        if largest and session.stat().st_size > largest * 1e6:
            continue
        for stored in stored_papers(session):
            record = {name: stored.get(name) for name in FIELDS}
            key = json.dumps({**record, "authors": None})
            if key in seen:
                continue
            seen.add(key)
            paper = SimpleNamespace(**record)
            if not may_have(paper.doi, paper.pdf_url, paper.url) and not any(
                    may_have(version["doi"], version["pdf_url"])
                    for version in textsearch.known_versions(paper)):
                continue
            text = textsearch.full_text_found(paper, pdf_sha256=False)
            if text.usable and text.text:
                yield {**record, "text": text.text, "paged": text.paged}


def judged_twice(record: dict, text: str):
    """The outcome by the title alone and the one with the ids."""
    from scholar import textsearch

    letters = textsearch.TITLE_LETTERS
    textsearch.TITLE_LETTERS = float("inf")
    try:
        before = textsearch.judge_full_text(
            text, record["title"], paged=record["paged"])
    finally:
        textsearch.TITLE_LETTERS = letters
    ids = textsearch.WorkIds.of(SimpleNamespace(**record))
    return before, textsearch.judge_full_text(
        text, record["title"], paged=record["paged"], ids=ids)


def left_alone(record: dict, text: str, now) -> str | None:
    """What an id on the first page of `text` says that the outcome `now`
    passes over, in words, or None."""
    from scholar import textsearch
    from scholar.utils import arxiv_id_from_url

    if not record["paged"]:
        return None
    page = text.split("\f", 1)[0]
    ids = textsearch.WorkIds.of(SimpleNamespace(**record))
    if now.usable and now.identified is None:
        printed = set(textsearch.dois_of_page(page, ids))
        if printed and not printed & ids.dois:
            return ("the title, and only other DOIs alone on a line; an author "
                    + ("named" if ids.author_named(page) else "not named"))
    if now.reason == "title-not-found":
        link = arxiv_id_from_url(record["pdf_url"])
        stamps = textsearch.ARXIV_STAMP.findall(page)
        if link and textsearch.arxiv_key(link) in map(
                textsearch.arxiv_key, stamps):
            return "refused, with the stamp of its pdf_url"
    return None


PAGES_A_RECORD = 20
PAGES_LOOKED_AT = 200  # of those with a surname, for each record


def chance(records: list[dict], pdfs: Path, drawn: int) -> None:
    """How often an author of a record, and then the second sign, is on the
    first page of another paper."""
    from scholar import textsearch

    records = [record for record in records if record["paged"]]
    pages, naming = {}, {}
    for name in sorted({record["text"] for record in records}):
        with open(pdfs / name, encoding="utf-8", errors="replace") as text:
            pages[name] = text.read(60_000).split("\f", 1)[0]
        for word in set(textsearch.words_of(
                textsearch.without_accents(pages[name]))):
            naming.setdefault(word, []).append(name)
    print(f"first pages: {len(pages)}")
    draw = random.Random(944)
    records = draw.sample(records, min(drawn, len(records)))
    names = sorted(pages)
    tally = Counter()

    def others(record: dict, candidates) -> list[str]:
        """Those of `candidates` that are not the record's own paper."""
        return [name for name in candidates if name != record["text"]
                and not textsearch.title_in_text(record["title"] or "",
                                                 pages[name])]

    for record in records:
        ids = textsearch.WorkIds.of(SimpleNamespace(**record))
        for name in others(record, draw.sample(names, 5)):
            tally["random pages"] += 1
            tally["random pages with the title's sign"] += bool(
                sign_of_title(record["title"], pages[name]))
            tally["random pages that name an author"] += ids.author_named(
                pages[name])
        found = sorted({name for _, surname in ids.authors
                        for name in naming.get(surname[-1], ())})
        found = draw.sample(found, min(len(found), PAGES_LOOKED_AT))
        found = [name for name in found if ids.author_named(pages[name])]
        for place, name in enumerate(others(record, found)[:PAGES_A_RECORD]):
            page = pages[name]
            several = len(ids.surnames_named(page)) > 1
            titled = sign_of_title(record["title"], page)
            pair = sign_of_title(record["title"], page, 2, 1)
            for whose in ("all", "one a record")[:1 if place else 2]:
                pages_of = f"pages of others that name an author, {whose}"
                tally[pages_of] += 1
                tally[f"  {whose}: a second author"] += several
                tally[f"  {whose}: the title's sign"] += titled
                tally[f"  {whose}: either, the second sign"] += (
                    several or titled)
                tally[f"  {whose}: either, with two words in a row"] += (
                    several or pair)
    print(f"records drawn: {len(records)}; at most {PAGES_A_RECORD} pages of "
          "others that name an author, each")
    for words, count in tally.items():
        print(f"{count:7} {words}")


def sign_of_title(title: str | None, page: str, size: int = 3,
                  content: int = 2) -> bool:
    """Whether `size` words of `title` in a row, `content` of them no words
    such as "of", are on `page`, as `WorkIds.second_sign` looks for them."""
    from scholar import textsearch

    title = textsearch.strip_tags(title or "")
    size = min(len(textsearch.words_of(title)), size)
    return size > 1 and bool(textsearch.word_runs(title, size, content)
                             & textsearch.word_runs(page, size, content))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("cache", type=Path)
    parser.add_argument("sessions", type=Path)
    parser.add_argument("--largest", type=float)
    parser.add_argument("--found", type=Path)
    parser.add_argument("--sample", type=int, default=0)
    parser.add_argument("--chance", type=int, default=0)
    options = parser.parse_args()
    own = borrow_cache(options.cache)
    try:
        if options.found and options.found.exists():
            records = [json.loads(line) for line in open(options.found)]
        else:
            records = list(with_a_text(options.sessions, options.cache,
                                       options.largest))
            if options.found:
                options.found.write_text(
                    "".join(json.dumps(record) + "\n" for record in records))
        if options.chance:
            chance(records, options.cache / "pdfs", options.chance)
        else:
            report(records, options.cache / "pdfs", options.sample)
    finally:
        shutil.rmtree(own)


def report(records: list[dict], pdfs: Path, sample: int) -> None:
    """Judge `records` and print the counts and the sample."""
    outcomes, passed_over, let_in = Counter(), Counter(), []
    texts = {"before": set(), "now": set()}
    for record in records:
        text = (pdfs / record["text"]).read_text("utf-8", errors="replace")
        before, now = judged_twice(record, text)
        for when, outcome in (("before", before), ("now", now)):
            if outcome.reason == "title-not-found":
                texts[when].add(record["text"])
        settled = "usable" if now.identified is None else (
            "usable by its " + now.identified.partition(":")[0] + " id")
        outcomes[before.reason or "usable", now.reason or settled] += 1
        passed_over[left_alone(record, text, now)] += 1
        if now.usable and not before.usable:
            let_in.append((record, now.identified, text))
    print(f"records with a cached text: {len(records)}")
    for (before, now), count in outcomes.most_common():
        print(f"{count:7} {before} -> {now}")
    print(f"different texts not matched by title: {len(texts['before'])} "
          f"before, {len(texts['now'])} now")
    for words, count in passed_over.items():
        if words is not None:
            print(f"{count:7} {words}")
    for record, identified, text in random.Random(944).sample(
            let_in, min(sample, len(let_in))):
        print(f"\n{record['text']} {record['doi']} "
              f"{identified or 'by the letters of the title'}")
        print(f"  stored: {record['title']} | "
              f"{', '.join((record['authors'] or [])[:3])}")
        print("  page 1:", " / ".join(
            line.strip() for line in text.split("\f")[0].splitlines()
            if line.strip())[:300])


if __name__ == "__main__":
    main()
