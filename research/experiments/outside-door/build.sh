#!/bin/sh
# PROTOTYPE. Builds the connector (a WebAssembly module), the door and the fake forge into build/.
# Needs Go 1.24 or later.
set -e
D=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$D/build"
(cd "$D/connector" && GOOS=wasip1 GOARCH=wasm go build -buildmode=c-shared -o "$D/build/git.wasm" .)
(cd "$D/door" && go build -o "$D/build/door" .)
(cd "$D/forge" && go build -o "$D/build/forge" .)
