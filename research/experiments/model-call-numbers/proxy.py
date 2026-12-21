#!/usr/bin/env python3
"""PROTOTYPE. What the kernel's model proxy could write down for each call.

It passes a call on to the stand-in, adds the `diagnostics` object to the
request, and writes one JSON line per call: the usage, the time to the first
word, and why the call missed the cache, both as the API says it and as a
comparison of the two requests says it.
"""
import http.client, json, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from compare import first_change, message_list

HOST, PORT, UP_HOST, UP_PORT, LOG = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
lock, calls = threading.Lock(), []   # (launch, request, message id) of each call that has ended


def call_before(launch, req):
    """The call of the same launch that this one goes on from: the one that shares the most leading messages."""
    new, best, shared = message_list(req), None, 0
    for other, old, ident in calls:
        if other != launch:
            continue
        old_list, n = message_list(old), 0
        while n < min(len(old_list), len(new)) and old_list[n] == new[n]:
            n += 1
        if n and n >= shared:
            best, shared = (old, ident), n
    return best


class Proxy(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_message = lambda *a: None

    def do_POST(self):
        # The first part of the path stands for the token of the launch.
        _, launch, rest = self.path.split("/", 2)
        body = self.rfile.read(int(self.headers["Content-Length"]))
        req = json.loads(body)
        with lock:
            before = call_before(launch, req)
        sent = {**req, "diagnostics": {"previous_message_id": before[1] if before else None}}
        started = time.monotonic()
        up = http.client.HTTPConnection(UP_HOST, UP_PORT)
        up.request("POST", "/" + rest, json.dumps(sent).encode(), {"Content-Type": "application/json"})
        resp = up.getresponse()
        self.send_response(resp.status)
        self.send_header("Content-Type", resp.headers["Content-Type"])
        self.send_header("request-id", resp.headers["request-id"])
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        usage, message, said, first = {}, None, None, None
        for line in resp:
            self.wfile.write(line)
            self.wfile.flush()
            if not line.startswith(b"data:"):
                continue
            event = json.loads(line[5:])
            if event["type"] == "message_start":
                usage, message = event["message"]["usage"], event["message"]["id"]
                said = event["message"].get("diagnostics")
            elif event["type"] == "content_block_delta" and first is None:
                first = time.monotonic() - started
            elif event["type"] == "message_delta":
                usage = {**usage, **event["usage"]}
        entry = {"launch": launch, "message": message, "after": before[1] if before else None, "model": req["model"],
                 "messages": len(req["messages"]), "tools": len(req.get("tools") or []),
                 "first_word_ms": round(first * 1000), "duration_ms": round((time.monotonic() - started) * 1000),
                 "usage": usage, "api_says": (said or {}).get("cache_miss_reason", {}).get("type"),
                 "loom_says": first_change(before[0], req) if before else None}
        with lock:
            calls.append((launch, req, message))
            with open(LOG, "a") as f:
                f.write(json.dumps(entry) + "\n")
            with open(LOG + ".bodies", "ab") as f:
                f.write(json.dumps({"launch": launch, "body": req}).encode() + b"\n")


ThreadingHTTPServer((HOST, PORT), Proxy).serve_forever()
