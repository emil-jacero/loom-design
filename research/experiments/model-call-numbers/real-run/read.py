#!/usr/bin/env python3
"""PROTOTYPE. Reads the numbers of each model call of a real run out of the journal of the engine. Usage: read.py <loom.db>"""
import gzip, json, pathlib, sqlite3, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from compare import first_change

db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
BASE, WRITE, READ, OUT = 2, 2.5, 0.10, 10     # Sonnet 5.5, dollars for a million tokens, on 2026-12-21
before, usages = None, []
for event, attrs in db.execute("SELECT event, attrs FROM journal WHERE event LIKE 'loom.model_call.%' ORDER BY seq"):
    a = json.loads(attrs)
    if event.endswith("start"):
        blob, = db.execute("SELECT data FROM bodies WHERE digest = ?", (a["request"]["digest"],)).fetchone()
        now = json.loads(gzip.decompress(blob))
        change = first_change(before, now) if before else None
        before = now
        continue
    u = a["usage"]; usages.append(u)
    print(f"call {len(usages)}: {a['model'] if 'model' in a else now['model']}, {a['status']}, {a['duration_ms']} ms, changed since the call before: {change or 'nothing'}")
    print("  " + json.dumps(u))
got, made = sum(u["cache_read_input_tokens"] for u in usages), sum(u["cache_creation_input_tokens"] for u in usages)
plain, out = sum(u["input_tokens"] for u in usages), sum(u["output_tokens"] for u in usages)
paid = (plain * BASE + made * WRITE + got * READ + out * OUT) / 1e6
none = ((plain + made + got) * BASE + out * OUT) / 1e6
print(f"\nthe run: read {got}, written {made}, plain {plain}, output {out}")
print(f"share read from the cache: {got / (got + made + plain):.0%}")
print(f"at list price: ${paid:.4f}, with no cache ${none:.4f}, saved {(none - paid) / none:.0%}")
for body, in db.execute("SELECT body FROM journal WHERE event = 'loom.step.end'"):
    for c in json.loads(body)["conversations"]:
        print("Dagger's own count, in the record of the step:", json.dumps(c["usage"]))
