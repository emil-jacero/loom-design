#!/usr/bin/env python3
"""PROTOTYPE. One line for each model call of the seven runs. Usage: reuse.py <the folder reuse>"""
import json, pathlib, sqlite3, sys
paid = 0
print(f"{'run':14}{'call':>5}  {'started':13}{'took ms':>8}{'read':>7}{'written':>8}{'plain':>6}{'output':>7}  request")
for home in sorted(p.parent for p in pathlib.Path(sys.argv[1]).glob("*/loom.db")):
    db, n, start = sqlite3.connect(f"file:{home}/loom.db?mode=ro", uri=True), 0, None
    for time, event, attrs in db.execute("SELECT time, event, attrs FROM journal WHERE event LIKE 'loom.model_call.%' ORDER BY seq"):
        a = json.loads(attrs)
        if event.endswith("start"):
            start = (time[11:23], a["request"]["digest"][:8]); n += 1
            continue
        u = a.get("usage")
        if not u:
            print(f"{home.name:14}{n:5}  {start[0]:13}{a['duration_ms']:8}  {a['status']} {a.get('error', '')}"); continue
        r, w, p, o = u["cache_read_input_tokens"], u["cache_creation_input_tokens"], u["input_tokens"], u["output_tokens"]
        paid += (p * 2 + w * 2.5 + r * 0.10 + o * 10) / 1e6
        print(f"{home.name:14}{n:5}  {start[0]:13}{a['duration_ms']:8}{r:7}{w:8}{p:6}{o:7}  {start[1]}")
print(f"\nall at list price: ${paid:.3f}")
