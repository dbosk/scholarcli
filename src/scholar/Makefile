MODULES+=	__init__.py
MODULES+=	scholar.py
MODULES+=	utils.py
MODULES+=	providers.py
MODULES+=	cache.py
MODULES+=	ratelimit.py
MODULES+=	config.py
MODULES+=	network.py
MODULES+=	crossref.py
MODULES+=	unpaywall.py
MODULES+=	europepmc.py
MODULES+=	preprint.py
MODULES+=	enrich.py
MODULES+=	abstract_check.py
MODULES+=	cli.py
MODULES+=	tui.py
MODULES+=	notes.py
MODULES+=	pdf.py
MODULES+=	review.py
MODULES+=	llm_review.py
MODULES+=	agreement.py
MODULES+=	query.py
MODULES+=	textsearch.py
MODULES+=	limit.py
MODULES+=	searching.py
MODULES+=	mergecopy.py
MODULES+=	toolgroups.py
MODULES+=	latexprose.py
MODULES+=	llmtools.py
MODULES+=	mcpserver.py
MODULES+=	agentjournal.py
MODULES+=	lessonseed.py
MODULES+=	__main__.py

DOC+=		scholar.tex
DOC+=		utils.tex
DOC+=		providers.tex
DOC+=		cache.tex
DOC+=		ratelimit.tex
DOC+=		config.tex
DOC+=		network.tex
DOC+=		crossref.tex
DOC+=		unpaywall.tex
DOC+=		europepmc.tex
DOC+=		preprint.tex
DOC+=		enrich.tex
DOC+=		cli.tex
DOC+=		tui.tex
DOC+=		notes.tex
DOC+=		pdf.tex
DOC+=		review.tex
DOC+=		llm_review.tex
DOC+=		agreement.tex
DOC+=		query.tex
DOC+=		textsearch.tex
DOC+=		limit.tex
DOC+=		searching.tex
DOC+=		mergecopy.tex
DOC+=		toolgroups.tex
DOC+=		latexprose.tex
DOC+=		llmtools.tex
DOC+=		mcpserver.tex
DOC+=		lessonseed.tex

.PHONY: all clean distclean

all: ${MODULES} ${DOC}
	${MAKE} -C tutorials all

__init__.py: scholar.nw
	${NOTANGLE.py}

__main__.py: cli.nw
	${NOTANGLE.py}

abstract_check.py: enrich.nw
	${NOTANGLE.py}

agentjournal.py: mcpserver.nw
	${NOTANGLE.py}

# Names left out of the book's index (#360).
include ../../doc/noindex.mk
${DOC}: ../../doc/noindex.mk
INCLUDE_MAKEFILES=../../makefiles
include ${INCLUDE_MAKEFILES}/noweb.mk

clean:
	${RM} ${MODULES} ${DOC}
	${MAKE} -C tutorials clean

distclean:
	${MAKE} -C tutorials distclean
