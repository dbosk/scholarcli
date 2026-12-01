# Identifiers that the woven book leaves out of noweb's index: no list
# of the chunks that use them under their definitions, no entry in the
# index of identifiers.  Why, and what belongs here: src/scholar/cli.nw,
# sec:woven-document, "A list that is long by right" (#360).
#
# Included by the Makefiles that weave (src/scholar, src/scholar/tutorials)
# before noweb.mk.  The filter stands first among the weave flags, so it
# runs after the filter that finds the definitions (autodefs) and before
# the one that marks the uses (finduses): a name with no definition left
# gets no uses either.
NOINDEX+=	search

noindex_space:=	$(subst ,, )
# noweave puts each of its arguments between single quotes when it reads
# them a second time, so the filter must hold none: double quotes inside.
NOWEAVEFLAGS+=	-filter 'sed -E "/^@index defn ($(subst ${noindex_space},|,$(strip ${NOINDEX})))$$/d"'
