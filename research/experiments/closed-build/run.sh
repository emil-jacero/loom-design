#!/bin/sh
# PROTOTYPE. Can a build work on a Dagger engine with no way out, when images and packages
# come through one door? It starts two Dagger engines of its own, so the engine that other work
# uses is not touched, and removes them at the end. It calls no model.
# Needs docker, go, python3, git and the dagger CLI of the same version as the engine image.
# Part C needs a clone of loom-engine in the folder beside loom-design. Usage: sh run.sh
D=$(cd "$(dirname "$0")" && pwd); cd "$D"
V=$(dagger version | awk '/version:/{print $2}'); IMG=registry.dagger.io/engine:$V
LOOM=${LOOM_ENGINE:-$D/../../../../loom-engine}
export DAGGER_NO_NAG=1
clean() {
  [ -n "$DOOR" ] && kill "$DOOR" 2>/dev/null
  [ -n "$OTHER" ] && kill "$OTHER" 2>/dev/null
  docker rm -f loom-exp-engine-build loom-exp-engine-open >/dev/null 2>&1
  docker network rm loom-exp-build >/dev/null 2>&1
  docker volume rm loom-exp-engine-build-cache loom-exp-engine-open-cache >/dev/null 2>&1
}
trap clean EXIT; clean
rm -rf work; mkdir -p build work/ws work/plain work/folder work/other
(cd door && go build -o ../build/door .) || exit 1

# Two workspaces, each a git repo of its own in work/, so the lock file that dagger writes lands there.
# work/plain is empty, for the steps. work/ws holds a copy of one module of Loom, for parts C and E.
if [ -d "$LOOM/modules/snapshot" ]; then
  git -C "$LOOM" archive HEAD dagger.toml dagger.lock modules/snapshot | tar -x -C work/ws
  python3 - <<'EOF'
import pathlib, re
p = pathlib.Path('work/ws/dagger.toml')
parts = re.split(r'(?m)^(?=\[)', p.read_text())
p.write_text(''.join(s for s in parts if not s.startswith('[sdks.python.scopes.') or s.startswith('[sdks.python.scopes."modules/snapshot"]')))
EOF
fi
for w in ws plain; do (cd work/$w && git init -q -b main . && git add -A && git -c user.name=exp -c user.email=exp.invalid commit -q --allow-empty -m copy); done
echo "one line of text" > work/folder/a.txt; echo hello > work/other/hello.txt

# A network with no way out. This computer has one address on it, and the door listens there.
docker network create --internal loom-exp-build >/dev/null
GW=$(docker network inspect loom-exp-build --format '{{(index .IPAM.Config 0).Gateway}}')
( exec ./build/door -listen "$GW:18092" -config callers.json -journal work/journal.jsonl >work/door.log 2>&1 ) & DOOR=$!
( cd work/other && exec python3 -m http.server 18093 --bind 0.0.0.0 >/dev/null 2>&1 ) & OTHER=$!   # stands for any other server of this computer
sleep 1
ENGINE_DOOR="http://tok-engine:x@$GW:18092"; STEP_DOOR="http://tok-step:x@$GW:18092"

N=0
step() { # $1 image, $2 the door for the step or "none", $3 flags of the exec, $4 script, $5... its arguments
  N=$((N+1)); img=$1; door=$2; flags=$3; script=$4; shift 4
  env=""; [ "$door" != none ] && for v in HTTP_PROXY HTTPS_PROXY http_proxy https_proxy; do env="$env | with-env-variable $v $door"; done
  cd "$D/work/plain"; timeout 400 dagger -c "container | from $img $env | with-file /s.sh \$(host | file $D/steps/$script) | with-env-variable TRY $N-$(date +%s) | with-exec $flags sh /s.sh $* | stdout" 2>>"$D/work/dagger.log" | sed 's/^/   /'
}
module() { # a call of the module, as the kernel of Loom makes it
  cd "$D/work/ws"; s=$(date +%s.%N)
  out=$(timeout 560 dagger api call --silent -m "$D/work/ws/modules/snapshot" --folder "$D/work/folder" files 2>>"$D/work/dagger.log" | tail -1)
  echo "   the module answered: ${out:-nothing}   ($(echo "$(date +%s.%N) $s" | awk '{printf "%.0f", $1-$2}') s, cold)"
}

echo "dagger $V"
echo
echo "== A. An engine on a network with no way out. It was told one thing: the address of the door."
docker run -d --name loom-exp-engine-build --network loom-exp-build --privileged -e HTTP_PROXY="$ENGINE_DOOR" -e HTTPS_PROXY="$ENGINE_DOOR" -v loom-exp-engine-build-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_ENGINE=container://loom-exp-engine-build
echo "A1. The engine pulls an image, and a container says what it holds:"; step alpine:3.22 none "" look.sh
echo
echo "== B. A build in a step that has its own address at the door"
echo "B1. A system package:";            step alpine:3.22 "$STEP_DOOR" "" build.sh apk
echo "B2. A Python package:";            step python:3.13-alpine "$STEP_DOOR" "" build.sh pip
echo "B3. A host that nobody granted:";  step alpine:3.22 "$STEP_DOOR" "" build.sh other
echo
echo "== C. A module of Loom, called as the kernel calls it"
if [ -d "$D/work/ws/modules/snapshot" ]; then module; else echo "   skipped: no clone of loom-engine at $LOOM"; fi
echo
echo "== D. Ways around"
echo "D1. A step with its own address at the door:";   step alpine:3.22 "$STEP_DOOR" "--disable-dagger-in-dagger" ways.sh "$GW:18092" own
echo "D2. A step that was given nothing:";             step alpine:3.22 none "--disable-dagger-in-dagger" ways.sh "$GW:18092" engine
echo "D3. A step asks Dagger's own API for a page on a host that nobody granted:";   step alpine:3.22 "$STEP_DOOR" "" around.sh http://example.com
echo "D4. The same, for a page on a host that the engine was granted:";              step alpine:3.22 "$STEP_DOOR" "" around.sh https://pypi.org/simple/requests/
echo "D5. The same, with --disable-dagger-in-dagger:";                                step alpine:3.22 "$STEP_DOOR" "--disable-dagger-in-dagger" around.sh https://pypi.org/simple/requests/
echo
echo "== E. The same module call on an engine as Dagger starts it, for the time"
docker run -d --name loom-exp-engine-open --privileged -v loom-exp-engine-open-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_ENGINE=container://loom-exp-engine-open
if [ -d "$D/work/ws/modules/snapshot" ]; then module; else echo "   skipped"; fi
echo
echo "== F. What the door wrote: calls, caller, host, outcome, megabytes that came in"
docker rm -f loom-exp-engine-build >/dev/null 2>&1; sleep 2   # the engine ends, so every open call is written
python3 - "$D/work/journal.jsonl" <<'EOF'
import collections, json, sys
rows = collections.defaultdict(lambda: [0, 0])
for line in open(sys.argv[1]):
    e = json.loads(line)
    key = (e['caller'], e['host'], e.get('refused') or 'passed on')
    rows[key][0] += 1; rows[key][1] += e['bytes_down']
for (caller, host, outcome), (n, size) in sorted(rows.items()):
    print(f"   {n:3}  {caller:36} {host:38} {outcome:18} {size/1e6:6.1f}")
EOF
