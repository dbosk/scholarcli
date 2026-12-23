# Texts that have lost the signs before their numbers

`measure.py PDFS` counts, over a PDF cache, the texts that scholar warns of
(`scholar.pdf.lost_signs`, issue 903) and those that the rule planned first
would have warned of. It only reads, and prints counts, or with `--list` the
hashes that name the files.

    python doc/eval/lost-signs/measure.py ~/.cache/scholar/pdfs
    python doc/eval/lost-signs/measure.py ~/.cache/scholar/pdfs \
        --files 1500 --pdftotext

The numbers in `src/scholar/pdf.nw` ("Signs that a text has lost") are of
2026-12-23, from the maintainer's cache of 9,464 PDFs with a text, with
pypdfium2 5.15.2. They were counted while the rule was made, by scripts that
this one replaces; the finished function was then run on the 202 texts they
gave (187 warned of, 15 that could not be checked) and on 300 others, and
agreed on each. Which of the signs were signs in
print was judged by looking at the pages around them, one or two places for
each font of a file.
