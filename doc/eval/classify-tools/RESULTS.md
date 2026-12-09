# llm classify without vs with tools: results (2026-12-08)

Arms: A = stored decision (old classifier; in the hard sample also agent/human decisions), B = current classifier without tools, C = current classifier with tools (#564). Model anthropic/claude-sonnet-5-5, --no-examples --no-enrich. Judges: three blind Fable agents (one per sample), redacted inputs, letters shuffled per paper; unblinded with judge-out/unblind.py and each sample's key/judge-key.json.

| Sample | n | A verdict ok | B verdict ok | C verdict ok | C cost/paper | B cost/paper |
|---|---|---|---|---|---|---|
| 1: random llm decisions (3 with full text) | 40 | 39 | 36 | 38 | $0.015 | $0.008 |
| 2: random llm decisions with full text | 32 | 27 | 27 | 28 | $0.018 | $0.007 |
| 3: hard (borderline, user's review list) | 23 | 14 | 13 | 20 | $0.033 | $0.009 |

Hard sample, the 13 papers the judge did not mark ambiguous: A 8, B 9, C 13 right. Reasons with false or unsupported claims about the paper (hard): A 1, B 7, C 1.
User's 5 unchecked decisions vs the judge: agree on 4; on the fifth (no abstract) the judge kept the paper from its full text and marked it ambiguous.
The 3 agent full-text rereads vs the judge: agree on 3 of 3.
C read full text on 12/32 papers of sample 2 and 13/14 papers with text in sample 3.
Total spend about $2.65 (model calls only; judges not counted).

Before #605, --no-examples did not keep arm C's `label_examples` tool from showing decided papers: C called it in 2 of the 40 papers of sample 1 (one call each, 188 and 142 characters returned) and in none of samples 2 and 3 (counted by the orchestrator from the runs' records), so 93 of its 95 readings were zero-shot as intended; B cannot call tools. A rerun after #605 would make C strictly zero-shot (README, Design).

Caveats: one judge per paper; small samples; 21 of 95 papers ambiguous per the judges, mostly because the research contexts leave cases open (see the judges' reports: new-technique boundary, categories of discarded records that bear on the claim, mixed results, dataset records, repair studies, verified code, no-abstract with full text at hand).
Per-sample details: summary.md, fulltext/summary.md, hard/summary.md; grades: judge-out/*.jsonl.
