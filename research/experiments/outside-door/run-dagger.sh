#!/bin/sh
# PROTOTYPE. The same door and forge, with the step inside a Dagger container.
# Usage: sh run-dagger.sh 18080:18080    (needs Go, git, curl and dagger)
D=$(cd "$(dirname "$0")" && pwd)
sh "$D/build.sh" || exit 1
W="$D/work-dagger"; rm -rf "$W"; mkdir -p "$W/repos"
export FORGE_SECRET=$(head -c 24 /dev/urandom | base64 | tr -d '/+=')
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null DAGGER_NO_NAG=1
FP=18081; DP=18080
git init -q --bare -b main "$W/repos/demo.git"; git -C "$W/repos/demo.git" config http.receivepack true
git init -q -b main "$W/seed"; echo "# demo" > "$W/seed/README.md"; git -C "$W/seed" add .
git -C "$W/seed" -c user.name=seed -c user.email=seed@example.invalid commit -q -m "first commit"; git -C "$W/seed" push -q "$W/repos/demo.git" main
cat > "$W/config.json" <<JSON
{"launches": {
  "tok-A": {"name": "loom://demo/run/r1/step/build/visit/1/launch/1", "run": "r1", "start": "person:owner",
            "grants": [{"connection": "forge", "acts": ["read", "push"], "repos": ["/demo.git"]}]},
  "tok-B": {"name": "loom://demo/run/r1/step/review/visit/1/launch/1", "run": "r1", "start": "person:owner",
            "grants": [{"connection": "forge", "acts": ["read"], "repos": ["/demo.git"]}]}},
 "connections": {"forge": {"upstream": "http://127.0.0.1:$FP", "connector": "$D/build/git.wasm", "user": "loom-agent", "secret_env": "FORGE_SECRET"}}}
JSON
"$D/build/forge" "$W/repos" 127.0.0.1:$FP "$(git --exec-path)/git-http-backend" 2>"$W/forge.log" & FPID=$!
"$D/build/door" "$W/config.json" 127.0.0.1:$DP "$W/journal.jsonl" 2>"$W/door.log" & DPID=$!
trap 'kill $FPID $DPID 2>/dev/null' EXIT
sleep 1
cd "$D"
dagger -c "container | from alpine/git:2.47.2 | with-service-binding door \$(host | service $1) | with-file /step.sh \$(host | file ./step.sh) | with-env-variable RUN_AT $(date +%s) | with-exec --use-entrypoint=false sh /step.sh | stdout" 2>"$W/dagger.log"
echo "exit of dagger: $?"
echo "== On the host afterwards"
echo "   the forge has on agent/dagger: $(git -C "$W/repos/demo.git" log -1 --format='%an | %s' agent/dagger 2>&1)"
echo "   the forge counted: $(curl -s http://127.0.0.1:$FP/_stats | tr -d '\n' | cut -c1-220)"
if grep -q "$FORGE_SECRET" "$W/journal.jsonl" "$W/dagger.log"; then echo "   the credential is in the journal or in Dagger's output: FOUND"; else echo "   the credential is not in the journal and not in Dagger's output"; fi
python3 - "$W/journal.jsonl" <<'PY'
import json,sys
for l in open(sys.argv[1]):
    r=json.loads(l); print("  ",json.dumps({k:r[k] for k in ('launch','for','act','refs','status','refused') if k in r and r[k] is not None}))
PY
