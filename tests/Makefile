TESTS+=		test_scholar.py
TESTS+=		test_providers.py
TESTS+=		test_cache.py
TESTS+=		test_ratelimit.py
TESTS+=		test_config.py
TESTS+=		test_network.py
TESTS+=		test_crossref.py
TESTS+=		test_unpaywall.py
TESTS+=		test_europepmc.py
TESTS+=		test_preprint.py
TESTS+=		test_enrich.py
TESTS+=		test_cli.py
TESTS+=		test_tui.py
TESTS+=		test_review.py
TESTS+=		test_notes.py
TESTS+=		test_llm_review.py
TESTS+=		test_agreement.py
TESTS+=		test_query.py
TESTS+=		test_textsearch.py
TESTS+=		test_limit.py
TESTS+=		test_searching.py
TESTS+=		test_mergecopy.py
TESTS+=		test_toolgroups.py
TESTS+=		test_latexprose.py
TESTS+=		test_llmtools.py
TESTS+=		test_mcpserver.py
TESTS+=		test_pdf.py
TESTS+=		test_utils.py
TESTS+=		test_tutorials.py
TESTS+=		test_lessonseed.py

CONFIG+=	conftest.py
CONFIG+=	tutorial_standins.py
CONFIG+=	tutorial_recordings.py

.PHONY: all clean distclean test

all: ${TESTS} ${CONFIG}

test_scholar.py: ../src/scholar/scholar.nw
	notangle -R"test [[scholar.py]]" $< | cpif $@

test_providers.py: ../src/scholar/providers.nw
	notangle -R"test [[providers.py]]" $< | cpif $@

test_cache.py: ../src/scholar/cache.nw
	notangle -R"test [[cache.py]]" $< | cpif $@

test_ratelimit.py: ../src/scholar/ratelimit.nw
	notangle -R"test [[ratelimit.py]]" $< | cpif $@

test_config.py: ../src/scholar/config.nw
	notangle -R"test [[config.py]]" $< | cpif $@

test_network.py: ../src/scholar/network.nw
	notangle -R"test [[network.py]]" $< | cpif $@

test_crossref.py: ../src/scholar/crossref.nw
	notangle -R"test [[crossref.py]]" $< | cpif $@

test_unpaywall.py: ../src/scholar/unpaywall.nw
	notangle -R"test [[unpaywall.py]]" $< | cpif $@

test_europepmc.py: ../src/scholar/europepmc.nw
	notangle -R"test [[europepmc.py]]" $< | cpif $@

test_preprint.py: ../src/scholar/preprint.nw
	notangle -R"test [[preprint.py]]" $< | cpif $@

test_enrich.py: ../src/scholar/enrich.nw
	notangle -R"test [[enrich.py]]" $< | cpif $@

test_cli.py: ../src/scholar/cli.nw
	notangle -R"test [[cli.py]]" $< | cpif $@

test_tui.py: ../src/scholar/tui.nw
	notangle -R"test [[tui.py]]" $< | cpif $@

test_review.py: ../src/scholar/review.nw
	notangle -R"test [[review.py]]" $< | cpif $@

test_notes.py: ../src/scholar/notes.nw
	notangle -R"test [[notes.py]]" $< | cpif $@

test_llm_review.py: ../src/scholar/llm_review.nw
	notangle -R"test [[llm_review.py]]" $< | cpif $@

test_agreement.py: ../src/scholar/agreement.nw
	notangle -R"test [[agreement.py]]" $< | cpif $@

test_query.py: ../src/scholar/query.nw
	notangle -R"test [[query.py]]" $< | cpif $@

test_textsearch.py: ../src/scholar/textsearch.nw
	notangle -R"test [[textsearch.py]]" $< | cpif $@

test_limit.py: ../src/scholar/limit.nw
	notangle -R"test [[limit.py]]" $< | cpif $@

test_searching.py: ../src/scholar/searching.nw
	notangle -R"test [[searching.py]]" $< | cpif $@

test_mergecopy.py: ../src/scholar/mergecopy.nw
	notangle -R"test [[mergecopy.py]]" $< | cpif $@

test_toolgroups.py: ../src/scholar/toolgroups.nw
	notangle -R"test [[toolgroups.py]]" $< | cpif $@

test_latexprose.py: ../src/scholar/latexprose.nw
	notangle -R"test [[latexprose.py]]" $< | cpif $@

test_llmtools.py: ../src/scholar/llmtools.nw
	notangle -R"test [[llmtools.py]]" $< | cpif $@

test_mcpserver.py: ../src/scholar/mcpserver.nw
	notangle -R"test [[mcpserver.py]]" $< | cpif $@

test_lessonseed.py: ../src/scholar/lessonseed.nw
	notangle -R"test [[lessonseed.py]]" $< | cpif $@

test_pdf.py: ../src/scholar/pdf.nw
	notangle -R"test [[pdf.py]]" $< | cpif $@

test_utils.py: ../src/scholar/utils.nw
	notangle -R"test [[utils.py]]" $< | cpif $@

test_tutorials.py: ../src/scholar/tutorials/walks.nw
	notangle -R"test [[tutorials.py]]" $< | cpif $@

# The process that stands in for scholar in the walks of the lessons.
tutorial_standins.py: ../src/scholar/tutorials/walks.nw
	notangle -R"[[tutorial_standins.py]]" $< | cpif $@

# Records the services' answers for the walks, and compares their shapes.
tutorial_recordings.py: ../src/scholar/tutorials/walks.nw
	notangle -R"[[tutorial_recordings.py]]" $< | cpif $@

conftest.py: ../src/scholar/cache.nw
	notangle -R"[[conftest.py]]" $< | cpif $@

test: all
	uv run pytest -v

INCLUDE_MAKEFILES=../makefiles
include ${INCLUDE_MAKEFILES}/noweb.mk

clean:
	${RM} ${TESTS} ${CONFIG}

distclean:
