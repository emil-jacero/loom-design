#!/bin/sh
# PROTOTYPE. Which numbers can the kernel's proxy write down for each model call that Dagger makes?
# It calls no model: a stand-in for the API answers. It starts one Dagger engine of its own and removes it.
# Needs docker, python3, git and the dagger CLI of the same version as the engine image. Usage: sh run.sh
D=$(cd "$(dirname "$0")" && pwd); cd "$D"
V=$(dagger version | awk '/version:/{print $2}'); IMG=registry.dagger.io/engine:$V; NAME=loom-exp-engine-num
HOST=$(ip -4 addr show docker0 | awk '/inet /{sub("/.*","",$2); print $2}')
clean() { [ -n "$A" ] && kill "$A" "$B" 2>/dev/null; docker rm -f $NAME >/dev/null 2>&1; docker volume rm $NAME-cache >/dev/null 2>&1; }
trap clean EXIT; clean
rm -rf work; mkdir -p work/repo; LOG=$D/work/calls.jsonl
(cd work/repo && git init -q -b main . && git -c user.name=exp -c user.email=exp.invalid commit -q --allow-empty -m empty)
python3 standin.py "$HOST" 18110 & A=$!
python3 proxy.py "$HOST" 18111 "$HOST" 18110 "$LOG" & B=$!
docker run -d --name $NAME --privileged -v $NAME-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_NO_NAG=1 DO_NOT_TRACK=1 DAGGER_ENGINE=container://$NAME ANTHROPIC_API_KEY=placeholder
cd work/repo
ask() { # $1 the launch, $2 the steps of the conversation
  ends=$(printf '%s' "$2" | tr -cd '{' | tr '{' '}')
  printf '{ llm(model:"claude-opus-5-5") { withoutDefaultSystemPrompt { withSystemPrompt(prompt:"You are a careful helper.") { %s { tokenUsage { inputTokens cachedTokenReads cachedTokenWrites outputTokens } } %s } } } }' "$2" "$ends" |
    ANTHROPIC_BASE_URL=http://$HOST:18111/$1 timeout 200 dagger query 2>>"$D/work/dagger.log" | tr -d ' \n' | grep -o '"tokenUsage":{[^}]*}'
}
P1='withPrompt(prompt:"first question") { step {'; P2='withPrompt(prompt:"second question") { step'
echo "dagger $V"
echo; echo "== What Dagger itself reports for a conversation of three calls, one of them with a tool"
echo "   $(ask three "withPrompt(prompt:\"USE-TOOL and then answer\") { step { step { $P2")"
ask again    "$P1 $P2" >/dev/null                                             # a second launch with the same start
ask system   "$P1 withSystemPrompt(prompt:\"The time is 10:39.\") { $P2" >/dev/null
ask effort   "$P1 withReasoningEffort(effort:\"high\") { $P2" >/dev/null
ask model    "$P1 withModel(model:\"claude-sonnet-5-5\") { $P2" >/dev/null
ask unpriced "$P1 withModel(model:\"claude-opus-5-6\") { $P2" >/dev/null
ask history  "$P1 withoutMessageHistory { $P2" >/dev/null
# Two conversations of one launch, at the same time.
ask both "withPrompt(prompt:\"about apples\") { step { $P2" >/dev/null & X=$!
ask both "withPrompt(prompt:\"about pears\") { step { $P2" >/dev/null; wait $X
cd "$D"
echo; echo "== What the proxy wrote down, and the sums from it"
python3 report.py "$LOG"
echo; echo "== Are the requests of two launches the same, byte for byte, up to the first message?"
python3 - "$LOG.bodies" <<'P'
import json, sys
from collections import defaultdict
first = {}
for line in open(sys.argv[1]):
    b = json.loads(line); first.setdefault(b["launch"], json.dumps([b["body"].get("tools"), b["body"]["system"]]))
print("   launches:", len(first), "  different starts:", len(set(first.values())))
P
echo; echo "== The two conversations at the same time: does each second call go on from the right first call?"
python3 - "$LOG" "$LOG.bodies" <<'P'
import json, sys
calls = [json.loads(l) for l in open(sys.argv[1])]; bodies = [json.loads(l)["body"] for l in open(sys.argv[2])]
topic = {c["message"]: b["messages"][0]["content"][0]["text"] for c, b in zip(calls, bodies)}
for c in calls:
    if c["launch"] == "both" and c["after"]:
        print(f"   {c['message']} ({topic[c['message']]}) goes on from {c['after']} ({topic[c['after']]})")
P
echo; echo "== Changes planted by hand in a request that Dagger sent"
python3 planted.py "$LOG.bodies"
