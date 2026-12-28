"""How many cached texts are refused for their title, and what an id settles.

    python doc/eval/title-or-id/measure.py CACHE SESSIONS [--largest MB]
                                           [--found FILE] [--sample N]
                                           [--place]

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
an author of theirs. It prints counts alone. `--place` asks what a stricter
rule on the title would cost and stop (issue 961): the title must stand among
the first lines of one of the first pages, or have an author of the record
near it. Counted are the records' own texts that it refuses, and, of the texts
of other papers that hold a record's title before any reference list, those it
stops. With `--sample N` it shows N of each, to be looked at.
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


TOP_LINES = 20
LINES_NEAR = 6  # above and below the lines that hold the title


def read_pages(text: str) -> list[list[str]]:
    """The pages of `text` that `title_in_text` reads, before any reference
    list, each as its lines that are not blank."""
    from scholar import textsearch

    first = "\f".join(text.split("\f")[:textsearch.TITLE_PAGES])
    references = textsearch.REFERENCES_HEADING.search(first)
    return [[line for line in page.splitlines() if line.strip()]
            for page in first[:references.start() if references
                              else None].split("\f")]


def title_lines(title: str, text: str) -> list[tuple[list[str], int, int]]:
    """Where `title` stands in `text`: the lines of the page (`read_pages`),
    and the first and last of those, at most six, that hold it."""
    from scholar import textsearch

    found = []
    for lines in read_pages(text):
        for start in range(len(lines)):
            window = "\n".join(lines[start:start + 6])
            if textsearch.title_in_text(title, window) and not (
                    textsearch.title_in_text(
                        title, "\n".join(lines[start + 1:start + 7]))):
                found.append((lines, start, min(start + 6, len(lines))))
    return found


def well_placed(record: dict, ids, text: str) -> str | None:
    """Why the stricter rule takes the title in `text`: "top", or "author"
    for one named near it; None when it does not."""
    from scholar import textsearch

    if any(textsearch.title_in_text(record["title"], "\n".join(
            lines[:TOP_LINES])) for lines in read_pages(text)):
        return "top"
    places = title_lines(record["title"], text)
    if any(ids.author_named("\n".join(
            lines[max(start - LINES_NEAR, 0):end + LINES_NEAR]))
           for lines, start, end in places):
        return "author"
    return None


def place(records: list[dict], pdfs: Path, sample: int) -> None:
    """What asking for the place of the title costs and stops."""
    from math import ceil

    from scholar import textsearch

    records = [record for record in records if record["paged"]
               and record["title"]]
    pages, holding, owners = {}, {}, {}
    for number, name in enumerate(sorted({r["text"] for r in records})):
        with open(pdfs / name, encoding="utf-8", errors="replace") as text:
            pages[name] = "\f".join(
                text.read(200_000).split("\f")[:textsearch.TITLE_PAGES])
        for word in set(textsearch.words_of(pages[name])) | set(
                textsearch.words_of(
                    textsearch.BROKEN_WORD.sub("", pages[name]))):
            holding[word] = holding.get(word, 0) | 1 << number
    names = sorted(pages)
    for record in records:
        owners.setdefault(record["text"], []).append(
            textsearch.words_of(textsearch.strip_tags(record["title"])))
    tally, refused, stopped, taken = Counter(), [], [], []
    seen = set()
    for record in records:
        title = textsearch.words_of(textsearch.strip_tags(record["title"]))
        if not title or (record["text"], *title) in seen:
            continue
        seen.add((record["text"], *title))
        ids = textsearch.WorkIds.of(SimpleNamespace(**record))
        own = pages[record["text"]]
        if textsearch.title_in_text(record["title"], own):
            why = well_placed(record, ids, own)
            kind = ("short" if len(title) <= textsearch.TITLE_MIN_WORDS
                    else "long")
            tally[f"own texts with the title ({kind}): {why or 'refused'}"] += 1
            if why is None:
                refused.append((record, record["text"]))
                tally["  of the refused, settled by an id on page 1"] += (
                    textsearch.id_on_first_page(
                        own, ids, record["title"])[0] == "own")
        if len(title) <= textsearch.TITLE_MIN_WORDS or \
                (None, *title) in seen:
            continue
        seen.add((None, *title))
        needed = ceil(textsearch.TITLE_SHARE * len(title))
        candidates = 0
        for first in range(len(title) - needed + 1):
            hold = -1
            for word in title[first:first + needed]:
                hold &= holding.get(word, 0)
            candidates |= hold
        while candidates:
            number = candidates.bit_length() - 1
            candidates ^= 1 << number
            name = names[number]
            if any(words == title or textsearch.title_chain(
                    title, words) >= needed for words in owners[name]) \
                    or not textsearch.title_in_text(
                        record["title"], pages[name]):
                continue
            why = well_placed(record, ids, pages[name])
            tally[f"other papers' texts with the title: "
                  f"{why or 'stopped'}"] += 1
            (taken if why else stopped).append((record, name))
    print(f"different texts: {len(pages)}; different titles: "
          f"{sum(key[0] is None for key in seen)}")
    for words, count in sorted(tally.items()):
        print(f"{count:7} {words}")
    for heading, found in (("stopped", stopped), ("taken", taken)):
        titles = Counter(record["title"] for record, _ in found)
        print(f"{heading}: {len(titles)} titles, the commonest in "
              f"{max(titles.values(), default=0)} texts")
    for heading, found in (("own texts refused", refused),
                           ("others' texts stopped", stopped),
                           ("others' texts taken", taken)):
        print(f"\n{heading}: {len(found)}")
        for record, name in random.Random(961).sample(
                found, min(sample, len(found))):
            print(f"\n  {name} {record['doi']}\n  stored: {record['title']}"
                  f" | {', '.join((record['authors'] or [])[:3])}")
            print("  page 1:", " / ".join(
                line.strip() for line in pages[name].split("\f")[0]
                .splitlines() if line.strip())[:220])
            for lines, start, end in title_lines(
                    record["title"], pages[name])[:1]:
                print(f"  line {start + 1}:", " / ".join(
                    line.strip() for line in lines[max(start - 1, 0):end])[
                        :260])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("cache", type=Path)
    parser.add_argument("sessions", type=Path)
    parser.add_argument("--largest", type=float)
    parser.add_argument("--found", type=Path)
    parser.add_argument("--sample", type=int, default=0)
    parser.add_argument("--chance", type=int, default=0)
    parser.add_argument("--place", action="store_true")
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
        elif options.place:
            place(records, options.cache / "pdfs", options.sample)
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
