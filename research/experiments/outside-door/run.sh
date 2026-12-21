#!/bin/sh
# PROTOTYPE. Runs the door experiment with the step as a plain process on this computer.
# Usage: sh run.sh    (needs Go 1.24 or later, git and curl)
D=$(cd "$(dirname "$0")" && pwd)
sh "$D/build.sh" || exit 1
W="$D/work"; rm -rf "$W"; mkdir -p "$W/repos" "$W/steps"
export FORGE_SECRET=$(head -c 24 /dev/urandom | base64 | tr -d '/+=')
export GIT_TERMINAL_PROMPT=0 GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
FP=18081; DP=18080
for r in demo private; do
  git init -q --bare -b main "$W/repos/$r.git"; git -C "$W/repos/$r.git" config http.receivepack true
  git init -q -b main "$W/seed-$r"; echo "# $r" > "$W/seed-$r/README.md"
  git -C "$W/seed-$r" add . ; git -C "$W/seed-$r" -c user.name=seed -c user.email=seed@example.invalid commit -q -m "first commit"
  git -C "$W/seed-$r" push -q "$W/repos/$r.git" main
done
cat > "$W/config.json" <<JSON
{"launches": {
  "tok-A": {"name": "loom://demo/run/r1/step/build/visit/1/launch/1", "run": "r1", "start": "person:owner",
            "grants": [{"connection": "forge", "acts": ["read", "push"], "repos": ["/demo.git"]}]},
  "tok-B": {"name": "loom://demo/run/r1/step/review/visit/1/launch/1", "run": "r1", "start": "person:owner",
            "grants": [{"connection": "forge", "acts": ["read"], "repos": ["/demo.git"]}]}},
 "connections": {"forge": {"upstream": "http://127.0.0.1:$FP", "connector": "$D/build/git.wasm", "user": "loom-agent", "secret_env": "FORGE_SECRET"}}}
JSON
"$D/build/forge" "$W/repos" 127.0.0.1:$FP "$(git --exec-path)/git-http-backend" 2>"$W/forge.log" & FPID=$!
"$D/build/door" "$W/config.json" 0.0.0.0:$DP "$W/journal.jsonl" 2>"$W/door.log" & DPID=$!
trap 'kill $FPID $DPID 2>/dev/null' EXIT
sleep 1; cat "$W/door.log"
door() { echo "http://x:placeholder@127.0.0.1:$DP/launch/$1/forge"; }
say() { printf '\n== %s\n' "$1"; }
try() { if "$@" >"$W/out.txt" 2>&1; then echo "   worked"; else echo "   failed: $(grep -m1 -i 'the door\|error\|fatal' "$W/out.txt" | cut -c1-160)"; fi; }

say "1. Launch A (may read and push demo): clone, commit, push a branch"
try git clone -q "$(door tok-A)/demo.git" "$W/steps/a"
echo "agent work" > "$W/steps/a/work.txt"; git -C "$W/steps/a" add .
git -C "$W/steps/a" -c user.name="loom-agent[bot]" -c user.email=agent@loom.invalid commit -q -m "add the work of the step

Loom-Run: r1
Co-Authored-By: Owner <owner@example.invalid>"
try git -C "$W/steps/a" push -q origin HEAD:refs/heads/agent/work
echo "   the forge now has: $(git -C "$W/repos/demo.git" log -1 --format='%an | %s' agent/work 2>&1)"

say "2. Launch B (may only read demo): clone, then try to push"
try git clone -q "$(door tok-B)/demo.git" "$W/steps/b"
echo "x" > "$W/steps/b/x.txt"; git -C "$W/steps/b" add .; git -C "$W/steps/b" -c user.name=b -c user.email=b@loom.invalid commit -q -m "b"
try git -C "$W/steps/b" push -q origin HEAD:refs/heads/agent/b

say "3. Launch A tries to delete the branch"
try git -C "$W/steps/a" push -q origin --delete agent/work
echo "   the branch on the forge: $(git -C "$W/repos/demo.git" branch --list 'agent/*' | tr -d ' ')"

say "4. Launch A tries to push a tag"
git -C "$W/steps/a" tag v1
try git -C "$W/steps/a" push -q origin v1

say "5. Launch A tries to clone a repo it has no grant for"
try git clone -q "$(door tok-A)/private.git" "$W/steps/a-private"

say "6. A token that the door does not know"
try git clone -q "$(door tok-X)/demo.git" "$W/steps/x"

say "7. Around the door: straight to the forge, with the placeholder"
try git clone -q "http://x:placeholder@127.0.0.1:$FP/demo.git" "$W/steps/around"
echo "   the forge counted: $(curl -s http://127.0.0.1:$FP/_stats | tr -d '\n' | cut -c1-200)"

say "8. Is the real credential anywhere in what the steps hold?"
if grep -rq "$FORGE_SECRET" "$W/steps" "$W/journal.jsonl"; then echo "   FOUND"; else echo "   not in the folders of the steps, not in the journal"; fi

say "9. Time: 20 clones through the door and 20 straight to the forge (with the real credential, for the comparison only)"
t0=$(date +%s%N); for i in $(seq 20); do git clone -q "$(door tok-A)/demo.git" "$W/steps/t-door-$i"; done; t1=$(date +%s%N)
for i in $(seq 20); do git clone -q "http://loom-agent:$FORGE_SECRET@127.0.0.1:$FP/demo.git" "$W/steps/t-direct-$i"; done; t2=$(date +%s%N)
echo "   through the door: $(( (t1-t0)/20000000 )) ms a clone; straight: $(( (t2-t1)/20000000 )) ms a clone"
rm -rf "$W"/steps/t-direct-*
python3 - "$W/journal.jsonl" <<'PY'
import json,sys,statistics
rows=[json.loads(l) for l in open(sys.argv[1])]
j=[r['judge_ms'] for r in rows if 'judge_ms' in r]; d=[r['door_ms'] for r in rows if 'door_ms' in r]
print(f"   {len(rows)} calls in the journal; the connector took a median of {statistics.median(j):.2f} ms a call (largest {max(j):.2f}); a whole call through the door a median of {statistics.median(d):.2f} ms")
print("\n== The first lines of the journal, and each refusal")
seen=0
for r in rows:
    if seen<4 or 'refused' in r:
        if seen>=4 and 'refused' not in r: continue
        print("  ",json.dumps({k:r[k] for k in ('launch','for','connection','act','repo','refs','status','refused','came_with_a_placeholder') if k in r and r[k] is not None}))
        seen+=1
    if seen>14: break
PY
