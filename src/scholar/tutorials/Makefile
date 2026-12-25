# The tutorials are literate sources: each <id>.nw tangles to the Markdown
# that pytorial runs (<id>.md, shipped as package data) and weaves to a
# chapter of doc/scholar.pdf (<id>.tex).  noweb.mk only knows how to tangle
# the suffixes in NOWEB_SUFFIXES, and it defines the rules at include time,
# so .md must be added *before* the include.
NOWEB_SUFFIXES+=	.md

MODULES+=	first-search.md
MODULES+=	reviewing-in-the-tui.md
MODULES+=	enrich-verify-export.md
MODULES+=	tiered-search.md
MODULES+=	llm-synthesis.md
MODULES+=	scholar-with-an-agent.md
MODULES+=	themes-while-screening.md

DOC+=		first-search.tex
DOC+=		reviewing-in-the-tui.tex
DOC+=		enrich-verify-export.tex
DOC+=		tiered-search.tex
DOC+=		llm-synthesis.tex
DOC+=		scholar-with-an-agent.tex
DOC+=		themes-while-screening.tex
DOC+=		patterns.tex
DOC+=		walks.tex

# The walk of each lesson, which tests/test_tutorials.py types
# (walks.nw): the root chunk <id>.walk.yaml of the lesson's source.
WALKS=		$(MODULES:.md=.walk.yaml)

.PHONY: all clean distclean

all: ${MODULES} ${DOC} ${WALKS}

%.walk.yaml: %.nw
	notangle -R"[[$@]]" $< | cpif $@

# A lesson's patterns are built from the pieces in patterns.nw, which
# notangle reads with the lesson (NOTANGLE takes every .nw prerequisite).
first-search.md: first-search.nw patterns.nw
reviewing-in-the-tui.md: reviewing-in-the-tui.nw patterns.nw
enrich-verify-export.md: enrich-verify-export.nw patterns.nw
tiered-search.md: tiered-search.nw patterns.nw
llm-synthesis.md: llm-synthesis.nw patterns.nw
scholar-with-an-agent.md: scholar-with-an-agent.nw patterns.nw
themes-while-screening.md: themes-while-screening.nw patterns.nw

first-search.tex: first-search.nw
reviewing-in-the-tui.tex: reviewing-in-the-tui.nw
enrich-verify-export.tex: enrich-verify-export.nw
tiered-search.tex: tiered-search.nw
llm-synthesis.tex: llm-synthesis.nw
scholar-with-an-agent.tex: scholar-with-an-agent.nw
themes-while-screening.tex: themes-while-screening.nw
patterns.tex: patterns.nw
walks.tex: walks.nw

# Names left out of the book's index (#360).
include ../../../doc/noindex.mk
${DOC}: ../../../doc/noindex.mk
INCLUDE_MAKEFILES=../../../makefiles
include ${INCLUDE_MAKEFILES}/noweb.mk

clean:
	${RM} ${MODULES} ${DOC} ${WALKS}

distclean:
	${RM} -Rf ltxobj
