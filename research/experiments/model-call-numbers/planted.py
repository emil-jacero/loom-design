#!/usr/bin/env python3
"""PROTOTYPE. Changes that Dagger did not make by itself, planted by hand in a request that it sent."""
import copy, json, sys
from compare import first_change

bodies = [json.loads(line)["body"] for line in open(sys.argv[1])]
before = bodies[1]                      # the second call of the first launch: a tool call and its result
def tried(what, change):
    now = copy.deepcopy(before); change(now)
    print(f"   {what:<44} {first_change(before, now) or '-'}")
tried("nothing", lambda r: None)
tried("one more message at the end", lambda r: r["messages"].append({"role": "user", "content": "more"}))
tried("two tools in another order", lambda r: r["tools"].reverse())
tried("one word in an earlier message", lambda r: r["messages"][0]["content"][0].update(text="another word"))
tried("the keys of a message block in another order", lambda r: r["messages"][0].update(content=[dict(reversed(b.items())) for b in r["messages"][0]["content"]]))
tried("only the cache marker moved", lambda r: r["messages"][0]["content"][0].update(cache_control={"type": "ephemeral"}))
