#!/bin/sh
# PROTOTYPE. Ways around four shortcomings of a Dagger engine, tried together and one by one.
# It starts engines, a door and a registry mirror of its own and removes them at the end. It calls no model.
# Needs docker, go, python3, git and the dagger CLI. Part 4 needs podman, run by an ordinary account. It uses the door of ../closed-build. Usage: sh ways.sh
D=$(cd "$(dirname "$0")" && pwd); cd "$D"
V=$(dagger version | awk '/version:/{print $2}'); IMG=registry.dagger.io/engine:$V
export DAGGER_NO_NAG=1
clean() {
  [ -n "$OTHER" ] && kill "$OTHER" 2>/dev/null
  docker rm -f loom-exp-engine-w1 loom-exp-engine-w2 loom-exp-engine-w3 loom-exp-door loom-exp-mirror >/dev/null 2>&1
  docker network rm loom-exp-noaddr >/dev/null 2>&1
  command -v podman >/dev/null && podman rm -f loom-exp-engine-rootless >/dev/null 2>&1
  [ -n "$LOADED" ] && podman rmi "$IMG" >/dev/null 2>&1
  docker volume rm loom-exp-engine-w1-cache loom-exp-engine-w2-cache loom-exp-engine-w3-cache >/dev/null 2>&1
}
trap clean EXIT; clean
rm -rf work-ways; mkdir -p work-ways/plain work-ways/other work-ways/door
(cd work-ways/plain && git init -q -b main . && git -c user.name=exp -c user.email=exp.invalid commit -q --allow-empty -m empty)
(cd ../closed-build/door && CGO_ENABLED=0 go build -o "$D/work-ways/door/door" .) || exit 1
cp ../closed-build/callers.json work-ways/door/callers.json
echo hello > work-ways/other/hello.txt
( cd work-ways/other && exec python3 -m http.server 18093 --bind 0.0.0.0 >/dev/null 2>&1 ) & OTHER=$!   # stands for any other server of this computer
cd work-ways/plain
N=0
step() { # $1 the door for the step or "none", $2 flags of the exec, $3 script (a path), $4... its arguments
  N=$((N+1)); door=$1; flags=$2; script=$3; shift 3
  env=""; [ "$door" != none ] && for v in HTTP_PROXY HTTPS_PROXY http_proxy https_proxy; do env="$env | with-env-variable $v $door"; done
  timeout 400 dagger -c "container | from alpine:3.22 $env | with-file /s.sh \$(host | file $script) | with-env-variable TRY $N-$(date +%s) | with-exec $flags sh /s.sh $* | stdout" 2>>"$D/work-ways/dagger.log" | sed 's/^/   /'
}

echo "dagger $V"
echo
echo "== 1. A closed network on which this computer has no address, a door with two legs, and a hardened engine"
# The network has no way out, and this computer gets no address on it. So a container cannot reach any server of the computer.
docker network create --internal -o com.docker.network.bridge.inhibit_ipv4=true loom-exp-noaddr >/dev/null
# The door is a container with one leg on the ordinary network and one on the closed one.
docker run -d --name loom-exp-door -v "$D/work-ways/door:/d:z" alpine:3.22 /d/door -listen 0.0.0.0:18092 -config /d/callers.json -journal /d/journal.jsonl >/dev/null
docker network connect loom-exp-noaddr loom-exp-door
DOOR=$(docker inspect loom-exp-door --format '{{(index .NetworkSettings.Networks "loom-exp-noaddr").IPAddress}}')
echo '{"security": {"insecureRootCapabilities": false}, "registries": {"docker.io": {"mirrors": ["mirror.gcr.io"]}}}' > "$D/work-ways/engine.json"
docker run -d --name loom-exp-engine-w1 --network loom-exp-noaddr --privileged -e DO_NOT_TRACK=1 -e HTTP_PROXY="http://tok-engine:x@$DOOR:18092" -e HTTPS_PROXY="http://tok-engine:x@$DOOR:18092" \
  -v "$D/work-ways/engine.json:/etc/dagger/engine.json:ro,z" -v loom-exp-engine-w1-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_ENGINE=container://loom-exp-engine-w1
echo "1a. A build in a step with its own address at the door:";   step "http://tok-step:x@$DOOR:18092" "--disable-dagger-in-dagger" "$D/../closed-build/steps/build.sh" apk
echo "1b. The other server of this computer, from the step:"
# Three addresses at which this computer could be found. They are passed in and not printed.
A1=$(docker network inspect loom-exp-noaddr --format '{{(index .IPAM.Config 0).Subnet}}' | sed 's|0/16|1|')
A2=$(docker network inspect bridge --format '{{(index .IPAM.Config 0).Gateway}}')
A3=$(ip -4 route get 1.1.1.1 | awk '{for(i=1;i<=NF;i++) if($i=="src") print $(i+1)}')
cat > "$D/work-ways/reach.sh" <<'EOF'
#!/bin/sh
try() { if env -u http_proxy -u HTTP_PROXY wget -q -T 4 -O /dev/null "http://$2:18093/hello.txt" 2>/dev/null; then echo "$1 reached"; else echo "$1 no answer"; fi; }
try "at the first address of the closed network:         " "$1"
try "at its address on Docker's ordinary network:        " "$2"
try "at its address on the local network:                " "$3"
EOF
step "http://tok-step:x@$DOOR:18092" "--disable-dagger-in-dagger" "$D/work-ways/reach.sh" "$A1" "$A2" "$A3"
echo "1c. What the door wrote:"
sleep 3; python3 - "$D/work-ways/door/journal.jsonl" <<'EOF'
import collections, json, sys
rows = collections.Counter()
for line in open(sys.argv[1]):
    e = json.loads(line); rows[(e['caller'], e['host'], e.get('refused') or 'passed on')] += 1
for (caller, host, outcome), n in sorted(rows.items()): print(f"   {n:3}  {caller:36} {host:34} {outcome}")
EOF
echo
echo "== 2. A registry mirror in place of the proxy setting, so that the engine has no token that a container could hold"
docker run -d --name loom-exp-mirror -e REGISTRY_PROXY_REMOTEURL=https://registry-1.docker.io registry:3 >/dev/null
docker network connect loom-exp-noaddr loom-exp-mirror
MIRROR=$(docker inspect loom-exp-mirror --format '{{(index .NetworkSettings.Networks "loom-exp-noaddr").IPAddress}}')
echo "{\"security\": {\"insecureRootCapabilities\": false}, \"registries\": {\"docker.io\": {\"mirrors\": [\"$MIRROR:5000\"]}, \"$MIRROR:5000\": {\"http\": true}}}" > "$D/work-ways/engine2.json"
docker run -d --name loom-exp-engine-w2 --network loom-exp-noaddr --privileged -e DO_NOT_TRACK=1 -v "$D/work-ways/engine2.json:/etc/dagger/engine.json:ro,z" -v loom-exp-engine-w2-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_ENGINE=container://loom-exp-engine-w2
echo "2a. The engine pulls an image through the mirror, and a container says what it holds:";   step none "--disable-dagger-in-dagger" "$D/../closed-build/steps/look.sh"
echo "2b. A step with its own address at the door still builds:";   step "http://tok-step:x@$DOOR:18092" "--disable-dagger-in-dagger" "$D/../closed-build/steps/build.sh" apk
echo
echo "== 3. A limit on the whole engine, because Dagger sets none for a container"
docker run -d --name loom-exp-engine-w3 --memory 1g --memory-swap 1g --privileged -e DO_NOT_TRACK=1 -v loom-exp-engine-w3-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_ENGINE=container://loom-exp-engine-w3
cat > "$D/work-ways/eat.sh" <<'EOF'
#!/bin/sh
echo "memory limit that the container sees: $(cat /sys/fs/cgroup/memory.max)"
tail /dev/zero; echo "the command that ate memory ended with code $?"
EOF
echo 'echo "the next step ran"' > "$D/work-ways/after.sh"
echo "3a. A step that eats memory, on an engine that may use 1 GB:";   step none "--disable-dagger-in-dagger" "$D/work-ways/eat.sh"
echo "3b. Is the engine still there, and does the next step run?"
echo "   engine: $(docker inspect loom-exp-engine-w3 --format '{{.State.Status}}, killed for memory: {{.State.OOMKilled}}, restarts: {{.RestartCount}}')"
step none "--disable-dagger-in-dagger" "$D/work-ways/after.sh"
echo
echo "== 4. The engine in a container of an ordinary account, so that root in a step is not root on this computer"
if command -v podman >/dev/null; then
  podman image exists "$IMG" || { docker save "$IMG" | podman load -q >/dev/null 2>&1; LOADED=1; }
  podman run -d --name loom-exp-engine-rootless --privileged -e DO_NOT_TRACK=1 "$IMG" >/dev/null 2>&1; sleep 8
  export DAGGER_ENGINE=container+podman://loom-exp-engine-rootless
  echo "   user namespace of this computer:        $(readlink /proc/self/ns/user | tr -dc 0-9)"
  echo "   root of the engine is, on this computer: $(if [ "$(podman exec loom-exp-engine-rootless awk 'NR==1{print $2}' /proc/1/uid_map)" = 0 ]; then echo root; else echo "an ordinary account, not root"; fi)"
  echo "4a. A container on that engine:";   step none "--disable-dagger-in-dagger" "$D/steps/inside.sh" | grep -E 'runs as|namespaces|device node|mount a file'
else
  echo "   skipped: no podman on this computer"
fi
