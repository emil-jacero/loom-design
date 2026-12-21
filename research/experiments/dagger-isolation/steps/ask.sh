#!/bin/sh
# PROTOTYPE. Inside a container: ask Dagger's own API for things of the computer that started the work.
# $1 is a folder on that computer, $2 the name of a variable in the environment of the dagger command.
if [ -z "$DAGGER_SESSION_TOKEN" ]; then echo "no token of Dagger's own: cannot ask"; exit 0; fi
AUTH=$(printf '%s:' "$DAGGER_SESSION_TOKEN" | base64 | tr -d '\n')
q() { body=$(printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'); wget -q -T 60 -O - --header "Authorization: Basic $AUTH" --header "Content-Type: application/json" --post-data "{\"query\":\"$body\"}" "http://127.0.0.1:$DAGGER_SESSION_PORT/query" 2>&1; }
say() { case "$1" in *'"errors"'*|'') echo "not given ($(printf '%s' "$1" | sed 's/.*"message":"//' | grep -o 'no such file[^"]\{0,20\}\|not found[^\\"]\{0,20\}' | head -1))";; *) echo "given: $(printf '%s' "$1" | cut -c1-110)";; esac; }
echo "the files of a folder on that computer:   $(say "$(q "{ host { directory(path: \"$1\") { entries } } }")")"
echo "the content of a file there:              $(say "$(q "{ host { file(path: \"$1/private.txt\") { contents } } }")")"
echo "a variable of the dagger command:         $(say "$(q "{ secret(uri: \"env://$2\") { plaintext } }")")"
ID=$(q "{ host { service(ports: [{backend: 18095, frontend: 18095}]) { id } } }" | sed -n 's/.*"id":"\([^"]*\)".*/\1/p')
R=$(q "{ container { from(address: \"alpine:3.22\") { withServiceBinding(alias: \"h\", service: \"$ID\") { withExec(args: [\"wget\", \"-q\", \"-T\", \"5\", \"-O-\", \"http://h:18095/hello.txt\"]) { stdout } } } } }")
case "$R" in *'"stdout":"hello'*) echo "a port that only that computer can reach:  reached";; *) echo "a port that only that computer can reach:  not reached ($(printf '%s' "$R" | grep -o 'exit code: [0-9]*\|bad address\|refused\|timed out' | head -1))";; esac
echo "its own files, through the same question: $(say "$(q "{ host { directory(path: \"/etc\") { entries } } }")" | cut -c1-70)"
