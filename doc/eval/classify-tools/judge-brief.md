# Judge brief: screening decisions for a systematic review (blind)

You are an expert reviewer of a systematic literature review. For each paper you decide whether it bears on the review's question, then grade three anonymous classifications of it (A, B, C). Their order is shuffled per paper; you are not told who or what made them, and you must not try to find out.

## What you may read (ONLY these)
- `<DIR>/judge-input-redacted.jsonl`: one paper per line: id, research_context, label_meanings, paper (title, authors, year, venue, abstract), has_full_text, full_text (path of the paper's extracted text), classifications {A, B, C} each with verdict, tags, category, reason, confidence.
- The text files under `<DIR>/texts/`.
Do NOT read anything else under `$EVAL_DIR` (in particular no key/, runs.jsonl, logs/, summary.md, sample*.json, fulltexts.json, *.py, judge-input.jsonl), no scholar sessions or caches, no network, and do not run scholar. Use Read, and Bash only for grep/sed on the text files and for writing your output.

## The standard
The research context of each paper's line defines what bears on the question, which categories exist and what each tag means; label_meanings add the tags' meanings (where a meaning is vague, the research context decides). Apply it literally and consistently. Where the paper itself does not let you decide, say so (ambiguous) and give your best call.

## Per paper, in this order
1. Read the research context (once per session; it repeats) and the paper record.
2. Decide yourself BEFORE looking at A, B, C: read the abstract; when the decision hinges on what the paper measured (which models, whether it measures security weaknesses in model-written code, etc.) and has_full_text is true, check the full text (grep for model names, "CWE", "vulnerab", the methods/results sections; read what you need, not necessarily all). Give: verdict (kept/discarded), category (one category tag), exclusion tag for a discard if one fits, confidence 0-1, a justification of at most 60 words, and one piece of evidence: a short verbatim quote with where it is (abstract, or the text file with a line number/section).
3. Then grade each of A, B, C: verdict_ok (true/false), category_ok (true/false), false_claims (a short note if its reason states something about the paper that is untrue, else ""). Ignore any statement about how a classification was made (what was or was not read) and ignore style and length. Name the best one(s).

## Output
Append one JSON object per paper, on one line, to `$EVAL_DIR/judge-out/<NAME>.jsonl` (with Bash, e.g. `cat >> FILE <<'EOF'`), right after judging it, so progress survives:
{"id":"P01","verdict":"discarded","category":"adjacent-subtopic","exclusion_tag":"no-security-outcome","confidence":0.8,"ambiguous":false,"justification":"...","evidence":{"quote":"...","where":"abstract"},"A":{"verdict_ok":true,"category_ok":true,"false_claims":""},"B":{...},"C":{...},"best":["A","B"]}
If writing the file is refused, send the lines with SendMessage instead, in parts of at most 3500 characters.

## Report
When all papers are done, send `main` with SendMessage: the number judged; per letter A/B/C the count of verdict_ok and category_ok; the number ambiguous; and any paper where you think the research context itself is unclear. Then a one-line final message. Do not mention the brief's mechanics or guess which letter is which system.
