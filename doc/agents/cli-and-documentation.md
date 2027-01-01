# Lazy subcommands, tutorials and the methods part

Agent notes for Scholar; the index is `AGENTS.md` in the repository root.

## Snowball and Tuxedo Subcommands (lazy)

`scholar snowball` and `scholar tuxedo` come from the git submodules
(do not edit them) through their `register_commands(app)` hooks, but are
imported only when they run (#130): importing them (pandas, Textual,
openai) at startup made every command 2.3-2.8 s slower. `app` is created
with `cls=LazySubcommandGroup` (`cli.nw`, `<<lazy subcommand group>>`),
which lists a `LazySubcommandStub` per name in `LAZY_SUBCOMMANDS` (name →
help text, a copy guarded by a drift test) when `find_submodule()` finds
a spec (`scholar.<name>`, then `<name>`; nothing imported), so help and
first-word completion import nothing. `resolve_command` (dispatch and
completion descent) swaps the stub for `load_lazy_subcommand(name)`, the
command the hook registers on a scratch Typer app. A failing import is a
one-line usage error (exit 2); under completion it completes to nothing.
There is no `register_submodules()` any more; tests need no setup. Keep
heavy imports out of `cli.py`'s module level (`scholar.crossref` loads
its cache on import): `TestLazySubcommands` runs `main()` in a child
interpreter and fails if `--help` imports tuxedo, snowball, openai or
`scholar.crossref`.

## Interactive Tutorials (`scholar tutorial`)

`scholar tutorial list|run|review` is [pytorial](https://github.com/dbosk/pytorial)
mounted through `pytorial.cli.add_typer_subcommand` in `cli.nw`
(`<<tutorial command>>`, namespace `scholar`). It serves pytorial's own
`using-tutorials` lesson plus the files named in `TUTORIAL_FILES`, in that
order (the order is the lesson order; a directory would list
alphabetically). An untangled checkout mounts nothing instead of failing.

- **Sources.** `src/scholar/tutorials/<id>.nw` tangles to `<id>.md` (what
  pytorial runs; gitignored, shipped as package data via
  `[tool.setuptools.package-data]`) and weaves to `<id>.tex` (a chapter in
  the Tutorials part of `doc/scholar.pdf`). The `.md` is the learner's
  text; the woven chapter explains *how the lesson teaches* (what a step
  varies, what it holds invariant, why the order), and that reasoning is
  the chapter's own content, so it goes in body prose, not `\ltnote`.
- **Sandbox.** `tutorial_shell_runner` sets `SCHOLAR_DATA_DIR` to
  `<workspace>/scholar-data` (per run, so `--restart` is a clean slate
  and practice sessions never reach the real session list),
  `SCHOLAR_CONFIG_DIR` to `<workspace>/scholar-config` holding a copy of
  the learner's configuration file while a step's shell runs
  (`copy_learner_config`, removed after the shell unless the lesson
  changed it; #940: the lessons keep the learner's email and proxy, and
  a lesson's `config -s` never writes the real file), the shell's
  histories to files of the workspace (`TUTORIAL_HISTORY_FILES`:
  `HISTFILE`, `PYTHON_HISTORY`, `SQLITE_HISTORY`; #940: pytorial's
  `bash --noprofile --norc -i` with the real HOME cut `~/.bash_history`
  to 500 lines. Since 0.11.0 pytorial itself gives bash and less no
  history file, so `LESSHISTFILE` is left to it (#967); `HISTFILE` stays
  so that a step recalls the commands of the steps before; Python and
  sqlite3 pytorial does not cover; Vim's viminfo and wget's hsts are
  left, see cli.nw `sec:tutorial-command`), and prepends
  the interpreter's bin dir to `PATH` (so `uv run scholar tutorial run`
  finds the same `scholar` and `llm`). The cache is shared on purpose.
  Rate-limit memory lives in the data dir, so lessons only use keyless
  providers (openalex, arxiv). Hook subprocesses (`check_command`,
  `post_command`) inherit the process environment, which the runner also
  updates; lessons validate with `required_patterns` only.
- **Anchors.** Steps validate on a regex for the command typed plus
  Scholar's own fixed output strings (`Saved session:`,
  `Queries by provider:`, `Exported:`, `Prompt (dry run):`, ...), never
  on ranking-dependent titles. Inside a code chunk a line must not start
  with `@` or `<<` (noweb markup): indent BibTeX examples by one space.
- **Adding a lesson.** Write `src/scholar/tutorials/<id>.nw` with root
  chunk `<<[[<id>.md]]>>=` and `id: <id>` in the front matter; add it to
  `src/scholar/tutorials/Makefile` (`MODULES` and `DOC` plus the two
  dependency lines), `TUTORIAL_FILES` in `cli.nw`, `SRC_TEX` in
  `doc/Makefile`, and an `\input` in `doc/scholar.tex`. The parametrised
  test in `cli.nw` then loads it with pytorial's parser, and the walk
  test needs its walk (next item).
- **Walks (#940).** `src/scholar/tutorials/walks.nw` (chapter
  `ch:tutorial-walks`) tangles `tests/test_tutorials.py` and
  `tests/tutorial_standins.py`. Each lesson defines the root chunk
  `<id>.walk.yaml` in pieces, one after each step's chunk (tangled by the
  tutorials Makefile, `WALKS`, gitignored): `title`, `typed`, `keys`,
  `miss`, `miss_keys`, `misses` (more near misses), `retries` (likely
  mistakes, each a list of visits `{typed, keys}` ending with the step
  done right), `not_typed`, or `answer`/`miss_answer`.
  `test_a_learner_can_walk_the_lesson` runs pytorial's `TutorialRunner`
  with `tutorial_shell_runner`, `pytorial.shell.run_interactive_shell`
  replaced by `run_scripted_shell` at `stty rows 24 cols 80`, that width
  added to its result (`type_at_once`; pager
  `timeout`/`gtimeout --foreground 60 less`, plain `less` without either;
  `TMOUT=30`; skipped with the reason without a PTY, bash or less,
  `WALKS_CANNOT_RUN`; `OLLAMA_HOST=127.0.0.1:9` so a developer's Ollama
  is not asked); each step's near misses run
  first in a copy of the workspace and must be refused by
  `validate_step`, and each retry, in a copy too, must pass on its last
  visit (`walker.stuck`). Every command a shell step's hint names (a
  code span beginning with `scholar` or `sessions`; `...` any text, a
  word in capitals one word) must be typed by the step's walk or the
  last visit of one of its retries (`hint_problems`, #941 round 2: two
  hints had never been run, and one failed its own step). The rule behind it (cli.nw
  `sec:tutorial-command`): every step can be finished after any mistake
  without `--restart`, so a step that changes the review checks the
  state (a listing, `sessions show` groups), never
  words printed only the first time (a second `accept` says "defines
  ... already", a second census finds nothing to sample). A check names
  the paper, not the number (#941 round 2): "Kept (6)" left a learner who
  decided one paper more stuck (until #642 a person's decision could be
  changed but not taken back to pending, and the lessons do not teach the
  undo); a check looks for the
  paper in its group with its labels, `\(\d+\)` where only the
  heading matters, and each walk has a retry with a decision more than
  asked. A step marked `by_hand: [N]` is also typed a key at a time
  on a terminal of N columns (`type_by_hand`, `TypedTerminal`: each key
  once echoed, each line once the shell, `> ` or the pager waits; a
  Python child on that terminal runs pytorial's real
  `run_interactive_shell`, which records the widths), since
  only typing by hand makes readline wrap a line at the margin (#941
  round 3: B5, C7, C10 at 80, A4, B8 at 60); the seeded lessons'
  steps are also walked at 60 columns (`NARROW`), where Rich wraps the
  listings, and a seeded lesson fails on any request the stand-ins
  answered (`ANSWERED`), since no service knows its papers.
  **Recorded answers** (#948, `sec:lesson-recordings`):
  `tests/tutorial_recordings.py` (tangled from `walks.nw`) records the
  services' answers to the lessons' requests in `tests/data/tutorials/`,
  shortened and without addresses; `--show` counts the requests and sends
  none. A recording is one request at most: the second (a retry, a page, a
  redirect) is not sent (`one_request`), and urllib3's own retries are off.
  It is written only when scholar's reader of the service found papers in
  the answer and reports no error; else the file from before stays and the
  run ends with exit 1, but goes on past a paper that Crossref does not know
  (404) or one without a DOI. A service's name stands for its missing
  recordings, a recording's own name asks again, and the last line is the
  command for what is missing: all runs together send at most 12, unless a
  request failed. Only `arxiv-search.xml` exists so far
  (`literate AND programming`, the first lesson's query, #991), and
  `arxiv_answer` replays it; OpenAlex (6 requests), Crossref (5) and S2 (1)
  need the maintainer's word, and their stand-ins are still made by hand.
  `test_a_service_still_answers_in_the_recorded_shape` (`--run-live`, one
  request a recording) tells a field that every recorded entry had and
  none has now, and a changed type.
  **A line typed across the margin** is pytorial's to read, since 0.11.0
  (its #43; scholar's own mend, `without_margin_wraps`, is gone, #967):
  its interactive shell records the terminal's widths in
  `ShellResult.window_columns`, and its checks replay the transcript as
  rows of that width. The widths are an attribute, not a field, so
  `dataclasses.replace` drops them: `tutorial_shell_runner` returns the
  very result it got. `slips: [N]` on a step (one has it, "What the
  theme means") types the walk by hand once for each of `SLIPS`:
  `corrected` (three wrong keys over the margin, taken back over it) and
  `resized` (the window at the other of 80 and 60 columns while typing,
  set back before the end); the old mend misread both. Still misread
  (pytorial's run.nw says so): a line typed after a program left its last
  line open, when an inputrc turns bracketed paste off. A transcript
  without widths is read as one line per newline.
  `scholar` and `llm` on the shell's PATH run the stand-in module: sockets refused except loopback (a `REFUSED` line
  fails the test), `requests` answered by hand-made OpenAlex, Crossref,
  arXiv, Semantic Scholar and Europe PMC answers (recorded ones would be
  better; none were made, no live requests), an `llm` plugin model
  `walk-model`, Textual run headless at 80x24 with the keys of
  `TUTORIAL_KEYS` (`type:WORD` types), `signal.alarm(120)`. The walk
  sets `CODEX_HOME` and `LLM_USER_PATH` to its own directories:
  `llm-openai-via-codex` sends `~/.codex/auth.json`'s token to
  chatgpt.com when models are listed, `llm-gpt4all` fetches gpt4all.io
  (its cache file is pre-seeded with `[]`). Fails on a blocked step, a
  passed near miss, a step without a walk, a changed file in its own
  `HOME` (600-line bash and Python histories, `.lesshst`, `.viminfo`,
  compared byte for byte; the history and XDG variables are removed
  for the walk), a shown command not typed
  (a ```` ```text ```` block is output, not read), or a command a sentence
  tells to type (`told_commands`: a code span after run/then/with that
  begins with scholar, llm, head or echo) not typed. 17 minutes for
  the seven lessons on 2026-12-24, 25 on 2026-12-27 with other work on
  the machine (scholar-with-an-agent 11 of them, its narrow and by-hand
  cases included; the four slip cases 17 seconds), so run it in the
  background; no marker (#978).
- **Spellings of a command (#940).** The lessons' regex patterns are built
  from the chunks of `src/scholar/tutorials/patterns.nw` (chapter
  `ch:tutorial-patterns`: `<<name option>>`, `<<provider option>>`,
  `<<format option>>`, `<<output option>>`, `<<source option>>`,
  `<<limit option>>`, `<<quote>>`, `<<end of word>>`,
  `<<rest of the command>>`, `<<options before the arguments>>`), which
  the tutorials Makefile gives to
  notangle with every lesson (a prerequisite of each `.md`). An option is
  required as `(?=<<rest of the command>>\s<<name option>><<quote>>NAME<<quote>><<end of word>>)`;
  the lookaheads stand right after the command's words, and positionals
  follow in order after `<<options before the arguments>>`. A new
  spelling goes there, once.
  `test_a_step_takes_every_spelling_of_its_commands` (walks.nw, no shell)
  respells every command a step shows or its walk types in each spelling
  the command's Typer options declare (`declared_options`: short glued
  and spaced, long spaced and with `=`, quoted, moved to the end, to the
  first option and before the arguments) and lengthens every
  word the pattern names to `<word>-old`, which must be refused
  (`longer_words`). In the book the lessons' listings show these chunks
  as "never defined" (noweb weaves one file at a time).
- **Lessons** (in order): first-search, reviewing-in-the-tui,
  enrich-verify-export, `tiered-search` (#310: one wording and its
  `--top 3` tier, a second wording, `sessions show`, a predicted then
  exported tier of two answers (with and without `--top`),
  `--rest-sample 2 --seed 7`, `sessions tier-sample --report` before and
  after the sample is decided), llm-synthesis, scholar-with-an-agent,
  themes-while-screening (#941, last).
  Every decision a lesson makes carries a label of the kind its rule
  needs (#793, mended in #940): a keep `supports-claim`, a discard
  `off-topic-false-hit`. reviewing-in-the-tui ("Screening with
  labels", #941) screens the invented seed review `sketching-birds`
  (below): `qualifies-claim` shown with its built-in meaning and then
  given the review's (`define`; checked under `Inclusion criteria`,
  since Scholar accepts `--kind exclusion` there and step 7's keep is
  then refused); `s` pressed on a pending paper (step
  3), then the paper kept with `T` and `supports-claim` (step 4); the
  false hit decided (its title says nothing of a discard; checked as the
  paper under `Discarded` with `off-topic-false-hit`, since the
  agent's gulls already carry that label); on the command line the two
  refused keeps (a theme alone, an exclusion label) run in step 6, the
  third (`qualifies-claim` plus the theme) in step 7, since once it is
  recorded the first is no longer refused; the theme defined with
  `--kind theme`, checked by the listing, and paper 5 shown under `Kept`
  with `qualifies-claim`. The `T` dialog's checklist has
  the focus once the session holds labels (`Tab` goes to the field); a
  changed verdict opens `Your reason (Enter; Escape skips)`. A paper in
  a group is matched from the group's heading to the first words of its
  title, and its labels up to its `doi:` line (`Kept
  \(\d+\):(?:(?!\nDiscarded \()[\s\S])*?Volunteer bird
  counters(?:(?!\n    doi:)[\s\S])*?\bsupports-claim\b`), which survives
  Rich's wrapping and less's pages.
- **The seed review** (`lessonseed.nw`, #941): `sketching-birds`,
  fourteen invented papers, six pending (every title ends in
  `(invented)`; the venue and the last sentence of each abstract say so
  too; the source is `scholar-lessons`, since listings print the source
  after the title; DOIs `10.5555/scholar-lesson.N`; a test exports the
  seed as BibTeX, CSV, report and audit table and finds the marks),
  an agent's verdicts on eight with one wrong keep (6) and one wrong
  discard (8), two proposals (one a near copy), two notes, the review's
  meanings and kinds, a grouping and one full text (paper 9, a PDF in
  the cache). Built by the code that builds a real review
  (`save_search`, `put_verdict`, `apply_writes`, `import_pdf`), so it
  follows the file format; built in a `.seed-*` directory beside the
  data and moved in whole, the session last, so a seed stopped halfway
  leaves nothing and is laid whole at the next start; a lay killed
  outright leaves its `.seed-*`, which the next lay removes once it is
  an hour old (`remove_stale_buildings`, also when the seed is there
  and none is laid; a younger one may be another lay's at work). The tutorial runner lays it for a lesson of
  `SEEDED_LESSONS` (`lesson_seed_cache`, from the lesson id pytorial
  passes as `prompt_name`), which also gets a cache in its workspace
  (`SCHOLAR_CACHE_DIR`), so that the invented PDF never reaches the
  learner's cache. llm-synthesis gives no `-t` (the default labels are offered)
  and its synthesis anchor accepts both `The review's research
  question:` (tools) and `## Research Question` (`--no-tools`).
  scholar-with-an-agent ("Agents that screen a session", #941) works
  on the seed: `llm context`, `scholar mcp` served twice (default: the
  five kept papers; `--limit '~s pending' --tool-groups
  read,review,propose --decide --blind`: six, each option paired in the
  text with the line it adds; the walk types both as shown, and the
  stand-in presses Ctrl-C once the server answers,
  `stop_servers_once_ready`, #1009), `llm status`, the
  agent's proposals (accept `feedback`, reject the near copy with
  `reject guided-walk --untag`, #919, which also takes it off the
  agent's paper and changes no verdict; a wrong accept is mended with
  `undefine`), a note
  dismissed by its id (the walk reads it from `-f json`; checked by the
  last listing, which holds no note about the review; a dismissed note
  cannot be restored, so dismissing the paper's note by mistake is
  mended by dismissing the review's too, which only the hint says), then `llm sample --kept --census`
  in the TUI (filter `f s`, `C` confirms, paper 6 discarded) and
  `--discarded --census` (paper 8 kept), both checked by the state of
  `sessions show`, not the sample's count (step 6: the four right keeps
  named under `Kept` and none of the agent's left unreviewed there;
  step 8: the pupils and the phones named under `Discarded`, and no
  `agent, unreviewed` in the `Decided by` block, read up to its blank
  line since Rich wraps its lines under 66 columns); the mends say to
  run the census again; a census of the keeps cannot
  find a wrong discard. The only search group
  it names is `search` (#953). The provenance steps (`-f bibtex+prov`,
  `prov check`, the six fields `PROV_REQUIRED_FIELDS` with `COUNTER`)
  moved to enrich-verify-export (steps 8-9).
  themes-while-screening ("Themes found while screening", #941) works
  on the seed: accept `feedback`; a claim to test as the context, then
  which themes it expects (a theme true of every paper divides nothing);
  an open question (a review keeps the kind its question gives it; the
  lesson changes it only to compare), which themes it expects (none it
  must have), and the theme `sketch-detail` coined on paper 12 in the
  TUI (checked in either order of the labels) and defined `--kind
  theme`; `llm synthesize --dry-run --no-enrich | grep -E
  "grouping|PROMPT:|research question:"` (offline, no model;
  `--no-enrich`, since a learner who kept paper 9, which has no
  abstract, by a slip in step 6 sent every later dry run to the
  services; the dry run prints its lines unwrapped
  through `print_dry_run_prompt`) shows the near copy `guided-walk` as a
  section of its own, the grouping's `guided-walks` left out, and the
  context at the head of every prompt; `reject guided-walk` (whose
  output offers `reject ... --untag`, #919, which cannot put
  `guided-walks` on; one sentence says so), then the lesson's own
  `sessions decide --untag guided-walk --tag guided-walks` (the keep
  becomes the learner's), checked by the dry
  run's line before the first section (no theme of the grouping left
  out, no `guided-walk` among the themes in no section; other coined
  themes may stand there); the dry run again with `--ignore-grouping`. `llm themes` is optional
  prose in the last step (it needs a model).
  OpenAlex, arXiv and HAL record `order: relevance`; Semantic Scholar
  (key optional) records relevance, `citations` (limited bulk) or
  `unknown` (unlimited) by `s2_order`, but its anonymous pool may refuse
  a learner, and DBLP (`date`) is a beta that searches titles only, so tiered-search poses the
  other-order contrast (S2 `citations`, IEEE `unknown`) as a question.
  A search a step refuses still ran and saved a record: the search steps
  say to `sessions retire-search tiers --record ID`. Pytorial's
  plain-string patterns collapse white space (Rich's wrapping is
  harmless); regex patterns do not, so multi-word regex anchors use
  `\s+`. Command patterns: names end with `(?=\s|$)`, long options take
  `[\s=]+`, lookaheads use `(?:.|\\\n)*` (continued lines);
  `TestTieredSearchPatterns` (cli.nw) feeds accepted and refused
  spellings. Tried live once (2026-11-23, two keyless OpenAlex requests).
- **Help pointers** (#310): `search`, `sessions export` and `llm
  classify` end their description with the lesson (`scholar tutorial
  run tiered-search`) and "Searching and screening" in doc/scholar.pdf
  (`TestHelpPointsToTheMethod`).
- **README** (#310): one section per kind of work.
  `TestReadmeCommands` (cli.nw, after the tutorial tests) parses every
  `scholar` command of its code blocks with the command line's own
  parser, every command of a line (split at `|`, `&&`, `||`, `;`, `&`
  by `shlex` with punctuation characters; redirections dropped; `uv
  run`, `env`, `VAR=...` prefixes taken off) (`make_context` down the
  groups, as Click's `Group.invoke`;
  Typer carries its own copy of Click, `typer._click`, so the test
  catches `typer.TyperException` with exit code 2, not
  `click.UsageError`), in a temp dir where the `.tsv`/`.bib` files a
  line names exist; nothing runs. A README command line must parse.

## The methods part of the documentation (#310, #311)

`doc/scholar.pdf` has a part after the Tutorials, "The methods behind
the defaults" (`doc/methods/methods.tex`, plain LaTeX, no code):
`procedure.tex` (the procedure, each step with its command and a
`\cref` to its grounds), `measured.tex` (our own measurements of
2026-11-23, anonymised; the scripts read private sessions and are not
published; it inputs `local-model.tex`, section
`sec:measured-local-model`, #423: a local model, gemma4 12B in Ollama,
against Sonnet 5.5 as the classifier's model, measured 2026-12-04, with
a model judge; its figures are copied from a private results draft of
aggregates, none recomputed; the evaluation's scripts, without paths or
session names, are in `doc/methods/local-model/`, outside the test
paths and `METHODS_TEX`'s wildcard, and are run by hand only; it
also inputs `tier-miss.tex`, section `sec:measured-tier-miss`,
#433: what the tier and the rest sample of the broad session
`insecure-code-newer` did not find that the named-model session
`insecure-code-recent` found, classes A-D, causes of D, the who-gains
year sample; #440 added the second trace (`who-gains-recent`,
subsection `sec:measured-tier-miss-second`, figures needing the 674 MB
`who-gains` are the chapter's), a cited-by step from the broad keeps
(`sec:measured-tier-miss-chain`, session
`insecure-code-newer-chain`, classified and agent-reviewed), the named
queries on OpenAlex full text (`sec:measured-tier-miss-fulltext`,
session `insecure-code-recent-fulltext`, with the hazards of
abstract-only screening) and "What the cases show"; proposals for
Scholar (subsection `sec:measured-tier-miss-proposals`, none
implemented; the header comment maps them to #436-#439, #444, #445; the
text names no issue) and the backing-claims rules it led to; figures
from the public report in dbosk/introagents at 68034d8 and its
correction c33811d, the chapters at b668813 and c7a7de9, cited by URL as
`@online` entries (`Introagents*2026`, `ClaudeSkills*2026` at 1eb1113
and 6e6592f, `Siegrist2026Hypergeometric` for E = nr/m), rechecked with
`doc/methods/tier-miss/tally.py` on the analysis's derived files; the
#440 figures recomputed from the sessions by `cells.py`, `named.py`,
`flat.py`, `chain.py`, `refs.py` (2 live OpenAlex requests),
`chained.py`, `fulltext.py` (`fetch.py` and `build.py` made the
answers and the chain session); DOIs of records named only where the
record is the point (allowed by the user on 2026-12-04); the
scripts `miss.py`, `blocks.py`, `tier.py` (class A against the
`--top 100` screen sheet, by title), `tally.py` take paths as arguments;
the query-label file is written by `insecure-code-newer-queries.sh
--print` at c7a7de9 (the command is in `miss.py`'s header);
the count of 148 records naming a model is the report's (its script
read the broad session and is not published);
`procedure.tex`'s "Sample the rest" points to it; and, last,
`open-reviews.tex`, section `sec:measured-open`, #891: what three
reviews of open questions for one book (dbosk/introagents, branch
`studying-workshop`, b286d09) taught: queries that name the expected
ways, known studies outside them, a trial of the criteria with two
models, the check of the usage reports, rounds with a sample by rank
(the review's own draw, before `--sample-ranks`), themes, bearing
against direction, imports; the figures are recomputed read-only from
the review's unpublished working files by
`doc/methods/open-reviews/recount.py DIR` (prints each with its file;
the header comment of `open-reviews.tex` lists them), the rest are
attributed to the record (`Introagents*2026` `@online` entries); its
limits: one author, one field, agents and a classifier as screeners,
no decision reviewed by a person, the uniform and the rank samples from
different searches, agents and `llm classify` never on the same
records. `procedure.tex` gained the steps "An open question or a
claim", "Context, criteria and themes" (links to `llm context`,
`sessions labels`, `llm themes`; Scholar cannot yet merge labels,
#823), "Decide what to extract", "Try the criteria first" and "Check
who screened" (after the tier); "Screen in tiers" looks up the tier's
abstracts first and imports a round's verdicts at once; "Sample the
rest" says what the report by rank is for and when one uniform sample
is enough; "Several wordings" asks for wordings of every required group
(the review's "learn" gap), "The named studies must come back" names
`sessions explain-miss` and says that passing does not show that
nothing is missed, and "Write what was done" asks for a reading of the
finished text by someone who did not write it. The procedure stays
short (about 2,000 words after #891's review: one number per new step,
the stories in `open-reviews.tex`). Literature in the steps: Munn2018,
ThomasHarden2008, Carroll2013, Buechter2020, Levac2010, Lefebvre2025;
the Munn and Chang2018 quotes are in `open-reviews.tex`),
`search.tex` (the literature search of 2026-11-23, sessions
`screenlit-q1..q4`, one agent screener), one backing chapter per claim
(`stopping.tex`, `abbreviated.tex`, `databases.tex`,
`llm-screening.tex`, known items in `reporting.tex`). Wording rules
(#252): nothing from memory; our measurements are "these cases"; a tier
is not a stopping rule; negatives as "none among N screened of M; a
sample of n held none (interval)". `doc/methods/tables/` is generated
from copies of the sessions (query lists and matrices with
`hits_label`, audit tables by `generate_audit_table --bearing-only`
with `--cited-from doc/bibliography.bib`); regenerate, do not hand-edit.
A query matrix is a whole `tabular` in its file: an `\input` inside a
tabular followed by `\bottomrule` fails ("Misplaced \noalign").
- `doc/bibliography.bib`: the review's 51 entries with provenance
  blocks (check with backing-claims' `check_provenance.py --quotes`);
  `\printbibliography` is in `scholar.tex`'s backmatter. The preamble
  loads `longtable` and `array` for the audit tables.
- #311: latexmk `-use-make` asks make for a missing `.bbl`, and tex.mk's
  `.aux` rule (bibtexu) came first; `doc/Makefile` has an explicit
  `ltxobj/scholar.bbl: ltxobj/scholar.bcf` rule running biber. The
  pdfTeX warning `name{noweb.}` came from noweb.sty itself: page ranges
  in "used in" lists (`342--46`) reach `\@nwhyperpagenum` with an empty
  label; the preamble leaves such a range unlinked.
- `TestMethodsPartSources` (cli.nw, after the woven-document guard)
  runs the unsettable-character check over `doc/methods/**/*.tex` and
  the non-comment lines of `doc/bibliography.bib` (comments hold the
  verbatim quotes, which biber never passes on).
- In `\texttt` (Bera Mono, T1) `--` sets as one dash: write `-{}-`.
