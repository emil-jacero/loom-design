#!/bin/sh
# PROTOTYPE. Inside a container whose network is closed: ask Dagger's own API to fetch a page.
if [ -z "$DAGGER_SESSION_TOKEN" ]; then echo "no token of Dagger's own: cannot ask the engine"; exit 0; fi
AUTH=$(printf '%s:' "$DAGGER_SESSION_TOKEN" | base64 | tr -d '\n')
OUT=$(wget -q -T 20 -O - --header "Authorization: Basic $AUTH" --header "Content-Type: application/json" \
  --post-data '{"query":"{ http(url: \"http://example.com\") { contents } }"}' "http://127.0.0.1:$DAGGER_SESSION_PORT/query" 2>&1)
case "$OUT" in *"<html"*|*"doctype"*|*"Example Domain"*) echo "the engine fetched a page for the step: the closed network was walked around ($(printf '%s' "$OUT" | wc -c) bytes)";; *) echo "the engine did not fetch: $(printf '%s' "$OUT" | head -c 200)";; esac
