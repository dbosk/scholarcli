# Scholar

A command-line tool for literature searches across many bibliographic
databases, and for the record of a systematic review built on them:
which searches were run, what each returned, who decided what about
each paper and why, and how the decisions can be checked.

Scholar searches, keeps every search and decision in a named review
session, and writes the session out as a report, an audit table, a
CSV or BibTeX with provenance. Every command takes `--help`; the
interactive tutorials (`scholar tutorial list`) walk through the work
in order, and `doc/scholar.pdf` documents the method and the code
(a literate program: the documentation and the implementation are one
text).

## Install

```bash
pipx install scholarcli
```

Or with `pip install scholarcli`, or `uv pip install scholarcli`.
Scholar needs Python 3.12 or later.

## A first search

```bash
scholar search "literate programming" -p openalex -l 20
scholar tutorial run first-search
```

The first line searches OpenAlex and prints the first 20 results. The
second starts the first lesson: each step opens a shell, you type the
command the step asks for, and Scholar checks the transcript before the
lesson moves on. Every lesson runs in its own workspace, so practice
sessions never appear among your own.

| Lesson | What it covers |
|---|---|
| `first-search` | search, providers, output formats, saving a session |
| `reviewing-in-the-tui` | screening with labels: the reason of a keep or a discard, themes, the review's own meanings |
| `enrich-verify-export` | abstracts and open access, retractions, exports, the provenance of sources |
| `tiered-search` | a search screened in tiers, a sample of the rest |
| `llm-synthesis` | setting up `llm`, LLM classification, an overview |
| `scholar-with-an-agent` | serving a review to an agent, its proposals and notes, checking its keeps and its discards |
| `themes-while-screening` | the themes a review needs, made while screening, near copies, the synthesis's sections |

Take them in this order: each builds on the ones above it. The agent
lesson checks an agent's verdicts with labels as the screening lesson
records them, and with samples as the tiered search draws them; the
themes lesson takes up the agent's proposals and the synthesis of the
LLM lesson. Three lessons (`reviewing-in-the-tui`,
`scholar-with-an-agent`, `themes-while-screening`) work on a small
review whose papers are invented for them, which each lesson lays out
anew, so no step needs a model, a key or the network; a step's optional
part that does says so.

```bash
scholar tutorial list                       # the lessons and your progress
scholar tutorial run --restart first-search # start a lesson over
scholar tutorial review first-search        # read back what you typed
```

## Searching

```bash
scholar search "federated learning" -p openalex -p s2 -l 200
scholar search "literate programming" -p openalex --in title-abstract -l 50
scholar syntax
scholar providers check
```

A search fetches every result unless `-l N` limits each provider to N;
`scholar syntax` lists what an unlimited search costs per provider, and
an unlimited search says on stderr when a provider reports 10,000
records or more for it. `--in title-abstract` matches the query in titles and
abstracts only, where the provider can (OpenAlex and its preprint
servers, Scopus, Web of Science); Semantic Scholar, DBLP, IEEE, arXiv
and HAL ignore it with a warning, and the OpenAlex semantic search
refuses it, as it refuses every filter.
DBLP has no abstracts: scholar searches its titles, for whole words
(`attack*` also finds "attacks"), with AND, OR, NOT, parentheses and
phrases, newest first; add `--enrich` for the abstracts.
`--exact` asks OpenAlex (and its preprint servers) for its unstemmed
search, where words match only as written (`exploitable`: 134,179
works on 2026-12-07, against 6,975,523 stemmed); the other
providers ignore it with a warning. OpenAlex is sent a phrase with
`~N` (`"insecure code"~3`, the words within 3 of each other); scholar
refuses the other `~N` forms for it: OpenAlex documents them, but its
answers on 2026-12-07 did not behave so (`scholar lint` says why).
Write `AND` between words that must all be found, and quotes around a
phrase. Words side by side are not the same search everywhere: most
providers require all of them, arXiv any of them. A search that sends
such words to arXiv says so on stderr and sends them as typed.
`scholar lint "QUERY" -p arxiv -p openalex` shows how a query is read and
what its providers do with it, without asking them; it also names phrases
that Semantic Scholar may widen and queries that may be too long for arXiv.
With `--count` it does ask them, for how many records the query finds and how
many without each of its groups, one request each: a group that removes many
is where a missing wording can hide many.
`scholar providers check` probes each configured provider once and
exits 1 when one of them fails, so it can stand before a long search.

| Provider | Name | Needs |
|---|---|---|
| Semantic Scholar | `s2` | `S2_API_KEY` optional |
| OpenAlex | `openalex` | `OPENALEX_API_KEY` optional (a key raises the daily budget OpenAlex grants), `SCHOLAR_EMAIL` optional |
| OpenAlex semantic search | `openalex-semantic` | as OpenAlex; opt-in, at most 50 ranked results |
| DBLP | `dblp` | nothing; searches titles only |
| arXiv | `arxiv` | nothing |
| HAL | `hal` | nothing |
| Web of Science | `wos` | `WOS_EXPANDED_API_KEY` or `WOS_STARTER_API_KEY` |
| IEEE Xplore | `ieee` | `IEEE_API_KEY` |
| Scopus | `scopus` | `SCOPUS_API_KEY`; `SCOPUS_INST_TOKEN` and `SCOPUS_VIEW` optional |
| SSRN, bioRxiv, medRxiv, ChemRxiv, Research Square, Preprints.org, IACR ePrint | `ssrn`, `biorxiv`, `medrxiv`, `chemrxiv`, `researchsquare`, `preprintsorg`, `iacr` | as OpenAlex (searched through OpenAlex, pinned to the server) |

Without `-p`, a search asks every available provider except the
semantic search and the preprint servers, whose papers a default search
already reaches through OpenAlex; `-p preprints` names arXiv, HAL and
all the preprint servers at once. `SCHOLAR_EMAIL` is the contact address for
the services that ask for one (OpenAlex, Crossref, Unpaywall, which
requires it). Scopus serves abstracts and full author lists only in its
COMPLETE view, which it grants to the subscribing institution's network
or with `SCOPUS_INST_TOKEN`; Scholar asks for it and falls back by
itself, and `scholar providers check` says which view you get.
`scholar --proxy socks5h://127.0.0.1:1081 search ...` (or
`SCHOLAR_PROXY`) routes the requests through a proxy, for example an
SSH tunnel to that network. `SCHOLAR_MAX_READ` sets how many
characters of a paper a language model may read in a turn of a
conversation (default 200,000; see the review section below). Searches are cached without expiry
(`scholar cache info`, `scholar cache clear`), and the quotas of the
providers that have one (IEEE's requests a day, Scopus's weekly quota,
OpenAlex's daily budget) are tracked across runs
(`scholar providers limits`).

### Settings

The settings above can also be kept in Scholar's configuration file,
so that they need not be exported in every shell:

```bash
scholar config email -s you@example.org
scholar config proxy -s socks5h://127.0.0.1:1081
scholar config                       # what the file holds
scholar config email -u              # remove a setting
scholar config --settings            # what applies, and where it comes from
scholar config tui.keys --settings   # the review TUI's keys and their ids
```

| Setting | Variable | What it does |
|---------|----------|--------------|
| `email` | `SCHOLAR_EMAIL` | contact address for OpenAlex, Crossref and Unpaywall |
| `proxy` | `SCHOLAR_PROXY` | proxy for every request (`--proxy` wins over both) |
| `user_agent` | `SCHOLAR_USER_AGENT` | User-Agent of every request |
| `max_read` | `SCHOLAR_MAX_READ` | characters of a paper a model may read in a turn |
| `scopus.view` | `SCOPUS_VIEW` | Scopus view: `auto`, `complete` or `standard` |
| `pdf.fetch` | `SCHOLAR_PDF_FETCH` | `on` or `off`: whether readers of full texts fetch a missing PDF |
| `pdf.order` | `SCHOLAR_PDF_ORDER` | the routes a fetch by DOI asks, in order: `s2`, `publisher`, `unpaywall` |
| `pdf.retry_user_agent` | `SCHOLAR_PDF_RETRY_USER_AGENT` | User-Agent of one more try of a link a publisher refused with a plain 403 (no retry when unset; `pdf fetch --user-agent` wins) |
| `tui.keys.<binding id>` | none | keys of the review TUI (see below) |
| `screener.name` | none | your name, the default of `--by` at a terminal (see "Your name on what you do") |
| `tools.classify`, `tools.ask`, `tools.tui`, `tools.themes`, `tools.synthesize`, `tools.mcp` | `SCHOLAR_TOOLS_CLASSIFY`, ... | the groups of tools a model or an agent gets there (see "Which tools a model gets"; `--tool-groups` wins over both) |

The environment variable wins over the file, so scripts that set a
variable keep working. The file is `config.json` in the platform's
configuration directory (`~/.config/scholar` on Linux), or in the
directory `SCHOLAR_CONFIG_DIR` names; Scholar writes it readable by
you only.
`scholar config` is the `config` command of
[typerconf](https://github.com/dbosk/typerconf), as in the maintainer's
other tools. It refuses names Scholar does not read and values a
setting cannot use (exit 2), before it stores them. API keys stay in
the environment (the provider table above names the variables): the
file is meant to be shown and copied, and keys should not travel with
it. A proxy may hold a user name and password in the file; Scholar
never shows them. A command keeps the proxy it started with, even if
the file changes while it runs.

`tui.keys.<binding id>` gives a binding of the review TUI other keys,
several separated by commas (`scholar config tui.keys.keep -s s,x`);
the keys given replace all of the binding's keys.
`scholar config tui.keys --settings` lists the ids (`keep`, `discard`,
`notes`, `down`, `abort`, ...) with the keys that apply now and what
they do where. A key that would take a key from another binding, or an
id no binding has, is refused (exit 2), with the id of the binding that
holds the key. One written into the file by hand is left out, and the
TUI says so when it starts. A key stored or removed that leaves another
stored key out is kept, with a warning that names it and why.

### Your name on what you do

When several people screen, every decision needs its screener's name, or
the agreement between them cannot be counted. Store yours once:

```bash
scholar config screener.name -s "Ada Example"
```

Commands then record it where you would give `--by`, and say so: `as Ada
Example (from your configuration; ...)`. A `--by` you give wins, so a
colleague at your machine gives theirs. The name is never guessed.

It is used only for a person at a terminal: standard input and output must
both be one. In a pipe or an agent's shell nothing is signed with it, and
the command does what it does without a name. Scholar cannot always tell an
agent from a person, though:

- An agent that works in a terminal of its own (as in `tmux`) passes for you,
  unless its program marks its shells, as Claude Code does (`CLAUDECODE` or
  `AI_AGENT`).
- So does an agent of Claude Code when it opens a window in a `tmux` that you
  already run: the window does not get the marks.
- A script that you run at your terminal counts as you, also one that an
  agent wrote.

So agents should always give `--source agent` and a `--by` of their own.

A file of verdicts (`--verdicts-file`) is never signed with your stored name,
since the verdicts may be a colleague's or an agent's. Neither is a file of
abstracts (`--abstracts-file`). Give `--by` with them, also for your own.

| Command | Your name is the default | When, or why not |
|---|---|---|
| `sessions decide` | yes | a person's decision, also with `-i`; never with `--source agent` or `llm`, nor with `--verdicts-file` |
| `sessions screen` | yes | only with `--as human`, and not with `--verdicts-file` |
| `sessions resume` | yes | the whole review |
| `search --review` | yes | the whole review (it has no `--by`; `sessions resume` has) |
| `sessions undo` | yes | a decision without a name is still taken back as one |
| `sessions relabel` | yes | who corrected the source |
| `sessions rescreen` | yes | with `--mark` |
| `sessions retire-search` | yes | who retired the search |
| `sessions known` | yes | with `--add` |
| `sessions set-abstract` | yes | who found the abstract; not with `--abstracts-file` |
| `sessions add` | yes | who found the work |
| `sessions labels` | yes | with `--untag`, `rename`, `merge` and `split` |
| `sessions reconcile` | yes | with `--keep-apart` |
| `sessions reset` | yes | without `--batch`; with it the name selects whose decisions are reset |
| `llm ask` | no | the name decides what the model is told |
| `sessions mark-redo` | no | the name selects the resets |
| `sessions withdraw-decision` | no | the name selects the decisions |
| `mcp` | no | the name is an agent's |

## Sessions

```bash
scholar search "literate programming" -p openalex -l 100 -n my-review
scholar sessions show my-review
scholar sessions decide my-review --source human --keep --doi 10.5555/example.1
scholar sessions decide my-review --source human --discard --tag off-topic --doi 10.5555/example.2
scholar sessions resume my-review
```

`-n` saves a search in a named session; another search with the same
name adds to it, and a paper found again keeps its decision.
`sessions show` lists each search with its outcome ("100 of 6,405
(capped at 100)"), the order its answer came in and the command that
repeats it, then the papers by status with their ids. `sessions decide`
records decisions without the interactive screen; `--source` says who
decided (`human`, `agent` or `llm`). A keep needs an inclusion label and
a discard an exclusion label (`sessions labels` lists them by kind).
`sessions resume` opens the review screen (lesson
`reviewing-in-the-tui`). Its keys follow the mail reader mutt's: `s`
keeps, `d` discards, `e` edits the notes, `o` sorts, `/` searches and
`n`/`N` find the next or previous match, `J`/`K` move to the next or
previous paper, `p` opens a paper's PDF, Tab goes to the next paper
still to be screened, `u` takes back your last decision of the run (again:
the one before), Enter or Space opens a paper, Home/End or `=`/`*`
go to the first/last paper, `z`/`Z` a page down/up, `l` filters as `f`
does, `O` sorts in reverse, and `B` opens a paper's page in a browser;
on a paper's screen `J` and `K` show the next and the previous paper,
`G` enriches it, Enter, Backspace, Space and `-` scroll, and `q`,
Escape or `i` go back; `ctrl+g` cancels a dialog; F1 lists every key.
The list gives each paper two lines and cuts a long title or a long list
of authors with "..."; Enter shows the whole. After a sort the cursor is
still on the paper it was on.

To decide a few papers yourself in the terminal, for instance when an
agent asks you about them, add `-i`:

```bash
scholar sessions decide my-review --doi 10.5555/example.3 -i
scholar sessions labels my-review define detection-only "Detects the problem; proposes no remedy."
```

`-i` shows the research context, the record (with `--grep`, the
passages a text search finds in the cached full text) and every label
to choose from with what it means, and asks the verdict, category,
tags and reason; each answer is saved as `sessions decide --source
human` would save it. `--pdf` opens each paper's PDF in your viewer as
it is shown (the key `p` or `o` opens it on demand). The keys are
the review TUI's: `s` keeps, `d` discards, `J` goes to the next paper
without answering, `K` back to the previous one, Tab to the next one
not yet answered, `u` takes back your last answer and asks that paper
again, `q` quits. An agent's earlier
verdict is shown only after yours, which is kept as a blind
screening, and so is the machine's record kept on a decision a human
already made (`--show-machine` shows both first). The keys `?` and
`m` ask a language model that reads the paper's cached full text with
tools: `?` opens a conversation about the paper (Enter asks, `ctrl+o`
asks for more of the last answer, `ctrl+g` stops the model or goes
back), `m` a classification, which is
stored unreviewed for you to confirm or change; every tool call is
shown with the tokens. In the conversation, `ctrl+t` lists the groups of
tools that the model can have ("Which tools a model gets"); the first gives
it a tool to propose its classification, so that you can classify the paper
together. Nothing is recorded until you leave the conversation, when
you record the proposal (as the model's, confirmed by you), edit it
(your answer then confirms or changes the model's), or leave it; a
quit asks first while a proposal waits. The review TUI (`sessions resume`) has
the same keys on a paper's screen. A model reads at most 200,000
characters of the paper a turn; `SCHOLAR_MAX_READ=300000` raises that
for the conversations and for `llm ask` (`--max-read` still wins
there), not for `llm classify`, whose cost the budget multiplies by
the number of papers it classifies (it takes `--max-read`). While the agent's
verdict is hidden, the model answers questions but does not classify,
and asking it ends your blind screening of that paper (you are asked
first): your verdict is then recorded as not blind, with what the model
read. A question about a decided paper is told its stored decision
(verdict, reason, who decided, and the passages a classifier read), but
nothing you may not see yet; `--without-decision` leaves it out. One
question
without the dialogue: `scholar llm ask my-review --doi 10.5555/example.3
"Which language did the students use?"`, told the paper's decision in
the same way (a machine verdict on a paper of a review sample is not
told; `--by NAME` tells only what `decide -i --by NAME` would show, so
`screener.name` is not used here; and
`--without-decision` tells nothing). The question is noted on a
decided paper under the `--by` name, and, as in `decide -i`, it ends
that screener's blind screening: a later `sessions screen` by the same
name is recorded as not blind;
`llm classify --tools --doi ...` classifies named papers this way. When a
model needs an abstract that is not stored, it is looked up then, together
with as many other papers without one as fit in the same requests, and
saved in the session (`--no-enrich`: never). A
model reading with tools may also propose a new label with its meaning
or leave you a note (about the paper or the review); they are saved in
the session apart from the glossary (`llm ask --read-only` writes
nothing). `sessions labels` lists the
labels in use with their meanings and edits the session's glossary,
then lists what models proposed and their notes: `accept LABEL`,
`reject LABEL` or `define LABEL MEANING` answers a proposal, `dismiss
ID` removes a note ("When themes change" below renames, merges and splits
labels);
with shell completion installed, Tab after `--tag` offers the session's
labels (in zsh and fish with their meanings), only those that fit when
`--keep` or `--discard` is already on the line.

#### When themes change

Themes are built while you read, so their names change. Three commands change
a label on every paper of a session at once:

```bash
scholar sessions labels my-review rename loops repetition --by alice
scholar sessions labels my-review merge iteration repetition --by alice
scholar sessions labels my-review split repetition nesting --doi 10.5555/example.3
```

`rename` gives a label another name, `merge` makes one label of two, and
`split` gives the papers that you name (`--doi`, `--paper-id`, or `--ids FILE`)
another label in place of the one they have; define the new label first. A
name that was renamed or merged away needs no definition: the split takes it
back into use with the meaning it had. If another copy of the work keeps the
old label, the answer names it.
`--dry-run` shows what would happen. No verdict changes, nor who gave it: the
numbers of `sessions agreement` stay as they were. What the screeners said, and
notes and reasons, keep the words that were used, and the command names the
places where the old name still stands. `sessions labels` shows what each
label was called before. The old name is still understood wherever you, an
agent or a model gives it. Each answer ends with the command that takes the
change back; for a merge that is `split repetition iteration --as-before`.
Scholar's own labels, such as `supports-claim`, keep their names.

#### Taking a decision back

A decision of an earlier run is taken back with a command, for one paper
at a time and only if it is your own:

```bash
scholar sessions undo my-review --doi 10.5555/example.3 --by alice
```

It shows what the paper is now and what it becomes, and asks. The paper gets
back the state it had before the decision, such as an agent's unreviewed
verdict; the state from before a decision of your own that you changed is not
kept, and the paper is then pending. The session keeps that the decision was
made and taken back, and no count of decisions or agreement holds it. A blind
verdict that you gave before you saw the machine's stays recorded and counts:
you cannot give it blind a second time. Labels that say how a search by
citations found the paper stay as well. An undo
is refused when somebody else has decided the paper since.

## Screening in tiers

```bash
scholar sessions export my-review -f screen-sheet --pending --top 50 -o tier1
scholar sessions export my-review -f screen-sheet --pending --top 50 --rest-sample 60 --seed 7 -o rest
scholar sessions tier-sample my-review --report
```

A large search can be screened in tiers: `--top 50` lists the pending
papers at place 50 or better in an answer ordered by relevance
(`--min-providers N` and `--provider P` are other conditions), as a
tab-separated sheet, and writes the counts of what was and was not
selected to `tier1-tier.json`. `--rest-sample 60 --seed 7` draws a
seeded random sample of the pending papers the tier leaves out and
records the draw in the session. Once the sample is screened,
`sessions tier-sample --report` gives the share of the sampled records
that bear on the question, with a 95% interval, and a sentence for a
method section; before that, it gives no rate. `--rest-name "Opus 4.8"`
also counts the pending papers below the tier that hold a name in title or
abstract, and prints the command that lists them. Lesson `tiered-search`.

```bash
scholar search -n my-review --group counter "q against the claim"
scholar sessions group-search my-review support --query "q for the claim"
scholar sessions export my-review -f screen-sheet --pending --top 50 --rest-sample 60 --seed 7 --sample-group counter --sample-group support -o rest
```

When the searches look in two directions, put each in a group, when
it is run (`--group`) or afterwards (`sessions group-search`).
`--sample-group` then draws a sample of the rest per group, from the
papers that group's searches found, all in one export; a paper drawn
for both groups is listed and screened once and counts in both rates,
and `sessions tier-sample` says how many drawn papers the groups share.

```bash
scholar sessions export my-review -f screen-sheet --pending --top 100 --rest-sample 60 --seed 7 --sample-ranks 300,1000 -o ranks
scholar sessions tier-sample my-review --report
```

`--sample-ranks` cuts the rest by each paper's best place in a
relevance-ordered answer instead (here 101 to 300, 301 to 1000, after
1000, and the papers without a place) and draws a sample from each group.
Once the samples are screened, `sessions tier-sample --report` says how
many bearing records each group had left, what the groups together show
of the whole rest, and which group has the highest share.

## Working on a review together

"I'm out of tokens, can you run this?" The file of a session can be sent to
a co-author and its copy merged when it comes back:

1. You send the session's file; `scholar sessions list -f json` names its
   `path`.
2. Your co-author puts it into their own sessions directory (`scholar
   sessions show FILE` says which that is) under the name that it has, for the
   session is found by it (not `my-review (1).json`, as a mail program may
   save it). They run what you asked for, such as `scholar llm classify
   my-review`, and send the file back. You can go on with yours meanwhile.
3. You merge it:

```bash
scholar sessions merge my-review ~/Downloads/my-review.json --dry-run
scholar sessions merge my-review ~/Downloads/my-review.json
```

No verdict is lost. Where both of you decided a paper, a person's verdict
stands over a machine's, else the later one, and the other is kept in the
record; the papers of yours that have another outcome now are listed first.
Your own earlier verdict, from another computer, is kept in the paper's
history. What you took back or corrected after you sent the file stays so.
Whatever else came in is named or counted. A label that one of you renamed,
merged or split is brought to its new name in the other's decisions too. Your
citation keys do not change. If you both go on, send the merged file back, and
your co-author puts it in the place of theirs; if they have worked on since,
they merge it instead, and the citation keys that the command lists stay
different in the two. Notes, PDFs and the verdicts that a running `scholar
mcp` has not saved are not in the file. The same command joins what you did on
two computers.

## The classifier and second screens

```bash
scholar llm context my-review "Does literate programming improve program documentation?"
scholar llm classify my-review --top 50 --count 20
scholar llm classify my-review --no-tools -n 2000 --per-request 50
scholar llm classify my-review --second-screen --over machine
scholar sessions screen my-review --as human --by "a colleague" --verdicts-file verdicts.tsv
scholar sessions agreement my-review
scholar sessions conflicts my-review --unresolved
scholar llm sample my-review --discarded -n 30 --seed 7
scholar llm sample my-review --report
```

`llm classify` asks a language model (through the
[`llm`](https://llm.datasette.io/) package and its default model) to
decide pending papers, with the human decisions as examples. Each
decision stores the model, the time, a prompt version, the model's
reason and its confidence, and is marked unreviewed until a human
confirms or changes it. Before the model is asked, the run estimates its
tokens (and its cost, with `--prices`), and `--dry-run` shows that estimate
with the prompt. Without tools the papers of a run share one request;
`--per-request N` divides them over several and saves each one's answers
before it sends the next; a request that fails leaves its papers pending.
`--second-screen` has the model screen decided
papers again and stores each answer as a screening beside the decision;
`sessions screen` stores a second screener's verdicts the same way.
`sessions agreement` gives the agreement between two screeners (with
Cohen's kappa and the prevalence and bias indices), and
`sessions conflicts` lists the papers they disagree on. `llm sample`
draws a seeded random sample of the model's unreviewed decisions for a
human to check, and `--report` gives how many of them the human changed,
with a 95% interval.

The model packages for OpenAI, Anthropic, Gemini, Mistral, Azure,
GitHub Copilot and GPT4All are installed with Scholar. To set keys and
the default model with the `llm` command of Scholar's own environment,
install with `pipx install --include-deps scholarcli`, then:

```bash
llm keys set anthropic
llm models                  # the models the installed packages offer
llm models default MODEL    # MODEL: one of those
```

Lesson `llm-synthesis`; `scholar llm synthesize` writes an overview of
the kept papers.

## Which tools a model gets

A model that classifies a paper, answers about one, groups the themes or
writes the synthesis does it with tools, and you choose which, in groups. The
choice is made in the same way in every command, and in `scholar mcp`:

```bash
scholar llm ask my-review --doi 10.5555/example.3 --tool-groups read,review \
  "How does this one differ from what I kept on the same subject?"
scholar llm classify my-review --tool-groups read,review,propose
scholar config tools.ask -s read,review,propose   # from now on
```

The groups are `read` (a paper, the research context and the labels),
`review` (the other kept papers with what was decided on them, the themes,
your notes, and a search of all of them), `propose` (new labels, and notes for
you, which you answer in `scholar sessions labels`), `decide` (decisions, with
`propose`), `synthesis` (the grouping, the sections and the conclusion),
`search` (queries tried in the databases) and `search-add` (queries added to
the review, with `search`).
What each place gives by itself, and what it can give:

|  | `read` | `review` | `propose` | `decide` | `synthesis` | `search` | `search-add` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `classify` | always | when asked | yes | - | - | - | - |
| `ask` | always | when asked | yes | - | - | when asked | when asked |
| `tui` | always | when asked | yes | when asked | - | when asked | when asked |
| `themes` | always | always | when asked | - | always | - | - |
| `synthesize` | always | always | when asked | - | always | - | - |
| `mcp` | always | yes | when asked | when asked | - | when asked | when asked |

`tui` are the conversations of the review TUI and of `sessions decide -i`.
There `ctrl+t` lists the groups with those that are on ticked: Space turns one
on or off, Enter gives the model what is ticked, for the rest of the
conversation, and the line under the conversation names what is on. `decide`,
the first of the list, gives it a tool to propose its classification, which
you record, edit or leave. In `llm themes` `ctrl+t` lists what can be given
there.

Every group makes each request longer: `review` by some 4,600 characters,
`propose` by some 1,800 (the help of each command says its own). After a
change in the middle of a conversation a provider that keeps a cache of it,
as Anthropic does, reads the whole of it anew.

A model with `review` still answers about its own paper. An answer from
another paper says that it is, and the quotes of a verdict are looked for in
its own paper alone.

`review` shows reasons and notes on other papers, and one of them may tell
what was decided on a paper whose verdict is to stay hidden. So it is not
given while a verdict is hidden from you: in blind review, with `--by NAME`
and in `sessions decide -i` as long as the session holds a machine's verdict
that nobody has reviewed and you have not seen, and in `llm ask` as long as a
review sample is not reviewed. Nor is it given with `--second-screen` and
`--without-decision`, or with `--no-examples`, which is a run without decided
papers. (Examples of a label come with `read`, as before: a few papers, never
one whose verdict is hidden.) If you ask for `review` all the
same the command refuses; a setting that gives it is left aside, with a line
that says so; where verdicts are hidden from you, both say how many and what
ends it. In the same way `llm ask --read-only` is `llm ask` without
`propose` and `search-add`. A setting never lets the agents of `scholar mcp`
record decisions: that takes `--decide`, or `decide` in `--tool-groups`, each
time. Nor does one let them, or `llm ask`, add searches.

### Models and agents that search

With `search` a model or an agent can try a query, and is told how many
records each database has for it, how many of the first page your review has,
and ten titles from all over that page. A try searches the fields and years
that your own queries search (`--in title-abstract`, `--year`), unless the
model chooses others, and says where it searched. It can list what was
searched, and check by meaning what the searches missed. Nothing is recorded.

With `search-add` it can add the search to the review, as `scholar search -n`
does, with a reason, or one work that it knows is missing by its DOI, as
`scholar sessions add` does. In the review TUI you are asked about each one,
with its counts, when you leave the conversation. `scholar mcp` and `llm ask`
have nobody to ask, so there giving the group is your consent. A search that
would bring more than 2,000 new records is refused (`--max-new-records`), and
so is what would bring more than that in the whole run, from the server's
start (`--max-new-records-total`; the same number unless you give it).
Several agents hear of each other's additions,
and see which searches overlap with their own before one is added.

The requests count against your own quotas, so a run may make 100 of each
service, of one with a daily quota a quarter of that (IEEE: 50), and none once
half of the day's quota is used. The queries are the model's, written after
reading the papers, which others wrote; they go to the databases under your
keys and address, and each is shown in the terminal and, for `scholar mcp`,
whole in the log (`--log`). The DOI of a work that is added goes to the
services that `scholar enrich` asks. `scholar sessions show`, the report and
the audit table say who asked for a search and why, and which searches, yours
too, were added after the screening had begun; they count the works that a
model or an agent added by hand apart from yours. The new records are pending,
and nobody screens them until you have them screened.

## Agents that read a review

```bash
scholar mcp my-review
scholar mcp my-review --limit '~s pending' --log reading.jsonl
scholar mcp my-review --ids sheet-001.tsv --blind
scholar mcp my-review --tool-groups read,review,propose
scholar mcp my-review --tool-groups read,review,search
```

`scholar mcp` loads a session once and serves scholar's reading tools on
it to agents such as Claude Code and the agents it starts, over the Model
Context Protocol: the research context, the labels, the papers and their
full texts, by passage, section or text search. It prints the line that
adds it to Claude Code, and runs until Ctrl-C. It serves the kept papers,
or those that `--limit` or `--ids` choose; `--blind` hides what the review
has decided, its themes too unless `--themes` is given; the meanings of the
labels are shown as you wrote them. Blind holds for agents that have no file
or shell tools of their own: one with them can read the session's file, your
notes and an earlier `--log`. Without `--blind` the choice of papers hides
nothing: the labels' examples and counts are those of the whole review. It
downloads a PDF, or looks up a missing abstract that an agent asks for, only with `--fetch`. An agent whose model takes images can
look at pages of a PDF as they are printed (`page_image`, at most four a
call), for a figure, a table, or a minus sign that the text has lost; each
costs most models some 1,600 tokens for as long as it stays in the
conversation.

It listens on this machine alone (127.0.0.1), and a request needs a token,
which is new at every start unless `SCHOLAR_MCP_TOKEN` sets it. Keep the
token off command lines: every user of the machine can read those while the
command runs. The printed line therefore names the variable, and Claude Code
takes its value from the environment you start it in. `SCHOLAR_MCP_TOKEN=...
claude` typed at a prompt stays in the shell's history; in bash, `read -rs
SCHOLAR_MCP_TOKEN; export SCHOLAR_MCP_TOKEN` lets you paste the value
instead. A program that runs as you can read the token; and what an agent
reads goes to its model's provider. The connection is plain HTTP on this
computer.

`--tool-groups` chooses what the agents may do, as for scholar's own models
("Which tools a model gets"): `read` (always given), `review`, `propose` and
`decide`. Without it, and without the setting `tools.mcp`, they get
`read,review`, and nothing is written.

Agents can screen over the server or from screen sheets
(`sessions export -f screen-sheet`). Over the server an agent can look at the
labels, at examples of them and at the paper's text while it decides, see
what the others propose, and be told at once what is wrong with a verdict.
From sheets it costs less: in one small trial on titles and abstracts, 0.009
dollars a paper against 0.020 over the server. Agents of Claude Code
did not connect again in that trial when the server had been stopped and
started, so start them anew after a restart.

Wait for the line that begins with `Serving` before you start the agents:
until then, and when the start ended with an error, nobody listens at the
address. In one screening the agents of a server that had ended answered
politely that they had no tools, and their client ended with status 0. So
treat an agent's client that is refused at the address of the setup line as
an error of its run, whatever its status, and look at the server's terminal.
An id in `--ids` that a paper had before `scholar enrich` or `sessions
reconcile` changed it still leads to the paper, and the server says so.

Agents with `propose` suggest labels that the review lacks, themes unless you
allow criteria too with `--propose-criteria`, and leave you notes where the
research context leaves a case open. Each is told of what the others propose,
marked
as not decided, and may give it to papers; it is never the reason of a
decision. `scholar sessions labels my-review` lists what waits, about a minute
after it was written, and there you `accept`, `define` in your own words,
`reject` or `dismiss` it while the agents work: the server takes up your
answer within seconds and tells them. A label that you reject stays on the
papers that carry it, but is no theme any more; `reject LABEL --untag` takes it
off them and leaves every verdict as it was. A blind
agent sees only what it
proposed itself, and with `--themes` the others' too, without whose.

How many themes agents propose depends on what you ask them. For an
exploratory review, where the themes are the result, a sentence like this in
the prompt that starts them asks for one per paper:

> For every paper you keep, name what it is about in the sense of the research
> question. If no theme and no proposed label names it, propose one before you
> record the decision.

In one small trial on invented settings (30 papers, 3 agents, one model) such a
sentence gave 9 themes, on 21 and 19 of 24 papers in two runs; without it, runs
gave 3 to 7 themes on 9 to 19 of them.

With `--decide`, agents also record decisions on the papers served:

```bash
scholar mcp my-review --ids sheet-001.tsv --decide
scholar mcp my-review --ids sheet-001.tsv --blind --decide --second-screen --by second-screener
```

Each decision is checked as `sessions decide --strict` checks a file, is
stored as an agent's, for you to review, and never replaces a human's. It is
on disk before the agent is told that it is recorded, as proposals and notes
are, and in the session
file after the next save, at the latest when the server stops; if the server
was killed, scholar says what waits and how to put it in.
`sessions check-batches` checks a run's batch as a whole, and
`sessions reset --batch` takes it back. All agents share the token and each
gives its own name, so the name stored with a decision is what the agent
calls itself, not proof; to be sure who decided, start one server per
screener, each with a token of its own and `--by`.

## Provenance

```bash
scholar search "literate programming" -p openalex -l 20 -n my-review -f bibtex+prov > refs.bib
scholar prov import refs.bib
scholar prov export refs.bib --in-place
scholar prov check refs.bib --quotes --metadata
scholar prov found-via doi:10.5555/example.1
```

`-f bibtex+prov` writes each BibTeX entry under a comment block that
records the search that found it (`FOUND-VIA`, a command that repeats
it) and has fields for the claim the entry backs, why it was picked, a
quote and how it was verified. `prov import` keeps those blocks in
`scholar notes`, and `prov export` writes them back above the entries.
`prov check` reports blocks with a field missing or left as a
placeholder, blocks no entry follows or whose header names another
key, quotes not found in the cached full text or abstract
(`--quotes`), and entries whose title, authors or year differ from
Crossref (`--metadata`); it changes nothing.
`prov found-via` prints, for each saved session that returned a paper,
the `scholar search` command that repeats the search. Lesson `enrich-verify-export`.

### Sharing notes with a co-author

```bash
# your co-author
scholar notes export bo.json
# you
scholar notes import bo.json
```

Notes belong to you, not to a session. `notes export` writes all of
them to a file, and `notes import` adds the notes of such a file to
yours. When you both have a note on a paper, both texts stay in it:
yours first, then a line with the file's name, then theirs. Importing a
file again changes nothing. A note that your co-author wrote under
another id of the paper (before it had its DOI, say) lies beside yours
until `scholar sessions reconcile` joins them. To restore a backup as it was,
`notes import FILE --replace` deletes the notes you have; it says how
many go, and asks.

## Full texts

```bash
scholar pdf quote https://arxiv.org/pdf/2301.00001.pdf --claim "Literate programs are easier to maintain."
scholar pdf import paper.pdf --doi 10.5555/example.1 --from "the publisher's site, by hand"
scholar pdf page 10.5555/example.1 8 --part lower -o table3.png
```

`pdf quote` downloads a PDF (or uses the cached copy) and lists the
passages that best match a claim, ranked by words and then by the
language model. Where a publisher answers scripts with a bot check,
Scholar stops; `pdf import` puts a PDF you fetched yourself in the cache
under its DOI or URL, where `pdf quote` and `llm classify --full-text`
find it. `pdf page` writes a page of a PDF, or a part of it larger, as an
image: what a text does not have, such as a figure, a table's columns, or
the signs that the text of some PDFs has lost. Pages are counted in the
file; the number printed on the page is told when it is another. The models
that `llm ask`, `llm classify` and `llm synthesize` ask can look at the same
images when they take any.

## What protects a session

Every save of a session merges with what another process saved
meanwhile, under a lock, and keeps the previous file as
`<name>.json.bak`. Commands that change many decisions at once
(`enrich`, `sessions reset`, `sessions relabel`, `sessions screen`, the
rest sample, ...) first keep a copy, `<name>.json.pre-<command>-<time>.bak.gz`
(gzip-compressed), the newest three per command. When a save cannot take the lock or
write the file (a full disk), the session is kept beside it, where there
is room, as `<name>.json.unsaved-<time>-...`, and

```bash
scholar sessions recover my-review.json.unsaved-20261123T101500Z-ab12cd
```

merges it back (`--discard` deletes it instead).

Beyond the newest three copies per command, Scholar deletes none of these
files by itself. `scholar sessions copies` lists them with their sizes and
ages, and with `--delete` it deletes the ones its options name, after
asking:

```bash
scholar sessions copies --kind runs --older-than 30 --keep-newest 1
scholar sessions copies --kind runs --older-than 30 --keep-newest 1 --delete
```

## Exports

```bash
scholar sessions export my-review -f all
scholar sessions export my-review -f table --lang en --label my-review -o audit
scholar sessions export my-review -f table --cited-from refs.bib -o audit
scholar sessions export my-review -f csv --spreadsheet-safe -o decisions
```

`-f all` writes a CSV with one row per decision and a LaTeX report with
its BibTeX file. A paper keeps its citation key in every later export
and in the synthesis, so your own document can cite from that file; when
two records of a paper are folded, the key that goes is kept in the
entry's `ids`, which biblatex reads with biber. `-f table` writes an audit table, a LaTeX fragment
with one row per work, the decision on it, the reason given for it and
its themes; with
`--cited-from` a row counts as cited when the text's `.bib` cites the
work. `--spreadsheet-safe` puts a `'` in front of every CSV cell that
begins with `=`, `+`, `-`, `@`, a tab, a carriage return or a line feed,
the full-width forms of `= + - @`, or `'` itself (the list of OWASP's
page on CSV injection); numbers in the numeric columns are left as
they are, and the default CSV holds the stored text, for scripts. Lesson `enrich-verify-export`.

## Documentation

`doc/scholar.pdf` is built from the literate sources in `src/scholar`
(`make -C doc`): the tutorials' design, the method ("Searching and
screening"), and every module with its tests.

## License

MIT License, see [LICENSE](LICENSE).
