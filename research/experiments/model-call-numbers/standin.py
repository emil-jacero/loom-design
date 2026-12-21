#!/usr/bin/env python3
"""PROTOTYPE. A stand-in for Anthropic's Messages API. No model is called.

It answers in the stream format of the API, and it acts out a prompt cache:
an entry is written at every cache marker, and a later request reads the
longest entry that its own start matches. A token is counted as four bytes.
It answers the `diagnostics` object in the shape of Anthropic's page, but it
makes no comparison: it says "unavailable" when it knows the call before.
The cache and the token counts are a simulation, so no number that comes out
of here says anything about a real model or a real bill.
"""
import hashlib, itertools, json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from compare import blocks_of

MINIMUM = 128        # tokens; the real API needs 512 or more, by model
THINKING_S = 0.3     # time before the first word
cache, seen, number = set(), set(), itertools.count(1)


def usage_of(req):
    digest, total, marks = hashlib.sha256(req["model"].encode()), 0, []
    for block, marked in blocks_of(req):
        digest.update(block)
        total += len(block) // 4
        if marked and total >= MINIMUM:
            marks.append((digest.hexdigest(), total))
    # The API looks back at earlier entries, so every block end is a place to read from.
    digest, count, read = hashlib.sha256(req["model"].encode()), 0, 0
    for block, _ in blocks_of(req):
        digest.update(block)
        count += len(block) // 4
        if digest.hexdigest() in cache:
            read = count
    written = max([t for _, t in marks] + [read]) - read
    cache.update(d for d, _ in marks)
    return {"input_tokens": total - read - written, "cache_creation_input_tokens": written,
            "cache_read_input_tokens": read, "output_tokens": 1,
            "cache_creation": {"ephemeral_5m_input_tokens": written, "ephemeral_1h_input_tokens": 0},
            "service_tier": "standard"}


class Api(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_message = lambda *a: None

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        n = next(number)
        ident, message = f"req_{n:03}", f"msg_{n:03}"
        usage, diagnostics = usage_of(req), None
        if "diagnostics" in req:
            before = req["diagnostics"]["previous_message_id"]
            if before is not None:
                diagnostics = {"cache_miss_reason": {"type": "unavailable" if before in seen else "previous_message_not_found"}}
            seen.add(message)
        last = req["messages"][-1]["content"]
        text = json.dumps(last)
        tools = [t["name"] for t in req.get("tools", [])]
        call = "USE-TOOL" in text and tools
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("request-id", ident)
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

        def event(kind, **body):
            self.wfile.write(f"event: {kind}\ndata: {json.dumps({'type': kind, **body})}\n\n".encode())
            self.wfile.flush()

        event("message_start", message={"id": message, "type": "message", "role": "assistant", "model": req["model"],
              "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage, "diagnostics": diagnostics})
        time.sleep(THINKING_S)
        if call:
            event("content_block_start", index=0, content_block={"type": "tool_use", "id": f"toolu_{n:03}", "name": tools[0], "input": {}})
            event("content_block_delta", index=0, delta={"type": "input_json_delta", "partial_json": "{}"})
        else:
            event("content_block_start", index=0, content_block={"type": "text", "text": ""})
            event("content_block_delta", index=0, delta={"type": "text_delta", "text": f"Answer number {n}."})
        event("content_block_stop", index=0)
        event("message_delta", delta={"stop_reason": "tool_use" if call else "end_turn", "stop_sequence": None}, usage={"output_tokens": 40})
        event("message_stop")


if __name__ == "__main__":
    ThreadingHTTPServer((sys.argv[1], int(sys.argv[2])), Api).serve_forever()
