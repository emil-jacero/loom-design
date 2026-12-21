#!/usr/bin/env python3
"""PROTOTYPE. The sums that Insight could show, worked out from what the proxy wrote down."""
import json, sys

# Dollars for a million tokens: input, 5 minute write, 1 hour write, read, output.
# From https://platform.claude.com/docs/en/about-claude/pricing on 2026-12-21.
PRICES = {"claude-opus-5-5": (4, 5, 8, 0.20, 20), "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10)}


def money(call):
    """What a call cost, and what it had cost with no cache. None when the price is not known."""
    if call["model"] not in PRICES:
        return None
    u, (base, w5, w1, read, out) = call["usage"], PRICES[call["model"]]
    made, got = u["cache_creation"], u["cache_read_input_tokens"]
    m5, h1 = made["ephemeral_5m_input_tokens"], made["ephemeral_1h_input_tokens"]
    paid = u["input_tokens"] * base + m5 * w5 + h1 * w1 + got * read + u["output_tokens"] * out
    plain = (u["input_tokens"] + m5 + h1 + got) * base + u["output_tokens"] * out
    return paid / 1e6, plain / 1e6


calls = [json.loads(line) for line in open(sys.argv[1])]
print("   launch     call      goes on from  read    written  plain  first word  loom says          api says")
for c in calls:
    u = c["usage"]
    print(f"   {c['launch']:<10} {c['message']:<9} {c['after'] or '-':<13} {u['cache_read_input_tokens']:<7} "
          f"{u['cache_creation_input_tokens']:<8} {u['input_tokens']:<6} {c['first_word_ms']:>5} ms    {c['loom_says'] or '-':<18} {c['api_says'] or '-'}")
print()
print("   launch     calls  share read from the cache   paid        with no cache   saved")
for launch in dict.fromkeys(c["launch"] for c in calls):
    mine = [c for c in calls if c["launch"] == launch]
    read = sum(c["usage"]["cache_read_input_tokens"] for c in mine)
    whole = read + sum(c["usage"]["input_tokens"] + c["usage"]["cache_creation_input_tokens"] for c in mine)
    costs = [money(c) for c in mine]
    if None in costs:
        cost = "the price of a model is not known, so no sum"
    else:
        paid, plain = sum(p for p, _ in costs), sum(q for _, q in costs)
        cost = f"${paid:.6f}   ${plain:.6f}       {(plain - paid) / plain:+.0%}"
    print(f"   {launch:<10} {len(mine):<6} {read / whole:>6.0%}                      {cost}")
