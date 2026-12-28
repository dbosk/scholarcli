# Texts whose title is not the record's

`measure.py CACHE SESSIONS` counts, over the cached texts of a user's
sessions, those that are refused since the stored title is not in them, and
those that an id on the first page, or the letters of the title, let in
(`scholar.textsearch.judge_full_text`, issue 944). It reads the cache and the
sessions and writes in neither; `cached_texts.py` holds the two readers.

    python doc/eval/title-or-id/measure.py ~/.cache/scholar \
        ~/.local/share/scholar/review_sessions --found found.jsonl
    python doc/eval/title-or-id/measure.py ~/.cache/scholar \
        ~/.local/share/scholar/review_sessions --found found.jsonl \
        --sample 30
    python doc/eval/title-or-id/measure.py ~/.cache/scholar \
        ~/.local/share/scholar/review_sessions --found found.jsonl \
        --chance 1000

The first run finds the records with a text, which took three quarters of an
hour for a million records, and keeps them, titles and all, in `found.jsonl`:
do not publish that file, nor what `--sample` prints.

The numbers in `src/scholar/textsearch.nw` ("What the rule does to a cache")
are of a run on 2026-12-24, 19:10, on the maintainer's 10,953 records with a
cached text: 367 refused for the title before, 234 with the ids. They move as
the sessions and the cache grow: runs earlier that day had 10,819 to 10,949.
`--chance` asks how often the second sign that a DOI needs stands on another
paper's page that names an author of the record: 160 of 1,355 pages, and 278
with two words of the title in place of three. It prints counts alone.

`--place` asks what a stricter rule on the place of the title would cost and
stop (issue 961). On 2026-12-28, on 9,149 texts, it refused 12 of the 8,859
that have their own record's title, of which 11 were the record's paper on
sight, and stopped 194 of the 328 pairs of a record and another paper's text
that holds the record's title before any reference list. The 328 are a lower
bound: pairs that pass only by the letters of the title, with other spaces, are
not looked for. The rule was left as it is. It takes a quarter of an hour once the records are found; with
`--sample N` it prints titles and first lines, which are not to be published.
