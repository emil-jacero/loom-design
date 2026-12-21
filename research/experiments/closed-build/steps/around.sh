#!/bin/sh
# PROTOTYPE. Inside a step: ask Dagger's own API to fetch the page $1 for it.
if [ -z "$DAGGER_SESSION_TOKEN" ]; then echo "no token of Dagger's own: cannot ask the engine"; exit 0; fi
AUTH=$(printf '%s:' "$DAGGER_SESSION_TOKEN" | base64 | tr -d '\n')
OUT=$(env -u http_proxy -u HTTP_PROXY wget -q -T 30 -O - --header "Authorization: Basic $AUTH" --header "Content-Type: application/json" \
  --post-data "{\"query\":\"{ http(url: \\\"$1\\\") { size } }\"}" "http://127.0.0.1:$DAGGER_SESSION_PORT/query" 2>&1)
case "$OUT" in *'"size"'*) echo "the engine fetched it for the step ($(printf '%s' "$OUT" | tr -dc '0-9') bytes)";; *) echo "the engine did not fetch it";; esac
