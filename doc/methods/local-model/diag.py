"""Send the saved B prompt once to local-gemma4 as scholar does
(model.prompt(text), no system prompt, no options) and save the raw answer.

Usage: python diag.py WORK_DIR

Reads WORK_DIR/b-gemma/runs/001.prompt.txt (the first Part B prompt of
gemma4) and sends it to the llm model alias local-gemma4: one request.
Writes WORK_DIR/diag-b-answer.txt (the answer) and WORK_DIR/diag-b-meta.json
(model, start, wall time, usage).
"""
import json, sys, time
from datetime import datetime, timezone
if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
    sys.exit(__doc__)
import llm
W = sys.argv[1]
prompt = open(f"{W}/b-gemma/runs/001.prompt.txt").read()
model = llm.get_model("local-gemma4")
started = datetime.now(timezone.utc).isoformat(timespec="seconds")
t0 = time.monotonic()
response = model.prompt(prompt)
text = response.text()
wall = round(time.monotonic() - t0, 2)
open(f"{W}/diag-b-answer.txt", "w").write(text)
meta = {"model": model.model_id, "started": started, "wall_seconds": wall}
try:
    u = response.usage(); meta["usage"] = {"input": u.input, "output": u.output, "details": u.details}
except Exception as e:
    meta["usage_error"] = repr(e)
try:
    meta["response_json"] = response.response_json
except Exception as e:
    meta["response_json_error"] = repr(e)
json.dump(meta, open(f"{W}/diag-b-meta.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps({k: v for k, v in meta.items() if k != "response_json"}, default=str))
