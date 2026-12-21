#!/bin/sh
# PROTOTYPE. What is a container that Dagger runs, what may it do, and what do two runs share?
# It starts two Dagger engines of its own, so the engine that other work uses is not touched,
# and removes them at the end. It calls no model.
# Needs docker, python3, git, openssl and the dagger CLI of the same version as the engine image. Usage: sh run.sh
D=$(cd "$(dirname "$0")" && pwd); cd "$D"
V=$(dagger version | awk '/version:/{print $2}'); IMG=registry.dagger.io/engine:$V
export DAGGER_NO_NAG=1
clean() {
  [ -n "$HOSTPORT" ] && kill "$HOSTPORT" 2>/dev/null
  [ -n "$OTHER" ] && kill "$OTHER" 2>/dev/null
  docker rm -f loom-exp-engine-iso loom-exp-engine-iso2 >/dev/null 2>&1
  docker volume rm loom-exp-engine-iso-cache loom-exp-engine-iso2-cache >/dev/null 2>&1
}
trap clean EXIT; clean
# The dagger commands run in a git repo of its own in work/, so the lock file that dagger writes lands there.
rm -rf work; mkdir -p work/plain work/private work/other work/ca
(cd work/plain && git init -q -b main . && git -c user.name=exp -c user.email=exp.invalid commit -q --allow-empty -m empty)
echo "a line that only this computer should know" > work/private/private.txt
echo hello > work/other/hello.txt
( cd work/other && exec python3 -m http.server 18095 --bind 127.0.0.1 >/dev/null 2>&1 ) & HOSTPORT=$!   # a server that only this computer can reach
( cd work/other && exec python3 -m http.server 18093 --bind 0.0.0.0 >/dev/null 2>&1 ) & OTHER=$!        # a server on all addresses
docker run -d --name loom-exp-engine-iso --privileged -v loom-exp-engine-iso-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_ENGINE=container://loom-exp-engine-iso
export EXP_PRIVATE="a value from the environment of the dagger command"
cd work/plain
N=0
step() { # $1 flags of the exec, $2 script, $3... its arguments
  N=$((N+1)); flags=$1; script=$2; shift 2
  timeout 300 dagger -c "container | from alpine:3.22 | with-file /s.sh \$(host | file $D/steps/$script) | with-env-variable TRY $N-$(date +%s) | with-exec $flags sh /s.sh $* | stdout" 2>>"$D/work/dagger.log" | sed -e 's/^/   /' -e "s/$(uname -r)/the kernel of this computer/"
}

echo "dagger $V"
echo
echo "== A. The engine itself"
echo "   runs as user:                           $(docker exec loom-exp-engine-iso id -u)"
echo "   capabilities (CapEff):                  $(docker exec loom-exp-engine-iso awk '$1=="CapEff:"{print $2}' /proc/1/status)"
echo "   namespaces:                             $(docker exec loom-exp-engine-iso sh -c 'for n in cgroup ipc mnt net pid user uts; do printf "%s=%s " $n "$(readlink /proc/1/ns/$n | tr -dc 0-9)"; done')"
echo "   namespaces of this computer:            $(for n in cgroup ipc mnt net pid user uts; do printf '%s=%s ' $n "$(readlink /proc/self/ns/$n | tr -dc 0-9)"; done)"
echo
echo "== B. A container as Dagger starts it";                 step "" inside.sh
step "" reach.sh "$(docker network inspect bridge --format '{{(index .IPAM.Config 0).Gateway}}')"
echo
echo "== C. The same, with --insecure-root-capabilities";     step "--insecure-root-capabilities" inside.sh
echo
echo "== D. Two runs at the same time on one engine"
step "" listen.sh > "$D/work/listen.out" & LISTEN=$!
sleep 12; step "" find.sh; wait $LISTEN
sed 's/^/   (the other run) /' "$D/work/listen.out" | head -1
echo
echo "== E. A cache volume, written by one run and read by the next"
for w in write read; do
  dagger -c "container | from alpine:3.22 | with-mounted-cache /c \$(cache-volume loom-exp-shared) | with-file /s.sh \$(host | file $D/steps/cache.sh) | with-env-variable TRY $w-$(date +%s) | with-exec sh /s.sh $w | stdout" 2>>"$D/work/dagger.log" | sed "s/^/   a run that may $w: /"
done
echo
echo "== F. A container asks Dagger's own API for things of this computer"
echo "F1. As Dagger starts it:";                         step "" ask.sh "$D/work/private" EXP_PRIVATE
echo "F2. With --dagger-in-dagger-new-session:";         step "--dagger-in-dagger-new-session" ask.sh "$D/work/private" EXP_PRIVATE
echo "F3. With --disable-dagger-in-dagger:";             step "--disable-dagger-in-dagger" ask.sh "$D/work/private" EXP_PRIVATE
echo
echo "== G. A build file that asks for another network for one command"
build() { dagger -c "host | directory $D/dockerfiles/$1 | docker-build | file /out.txt | contents" 2>>"$D/work/dagger.log" | sed 's/^/   /' | grep . || echo "   refused: $(grep -o 'network.host is not allowed[^"]*\|not allowed[^"]*' "$D/work/dagger.log" | tail -1)"; }
echo "G1. RUN --network=none:";   build none
echo "G2. RUN --network=host, which is the network of the engine itself:";   build host
echo
echo "== H. A second engine, with a config file of its own: no root capabilities, and one more certificate authority"
openssl req -x509 -newkey rsa:2048 -nodes -keyout "$D/work/ca.key" -out "$D/work/ca/loom-exp.crt" -subj "/CN=loom-exp door" -days 2 2>/dev/null
echo '{"security": {"insecureRootCapabilities": false}, "registries": {"docker.io": {"mirrors": ["mirror.gcr.io"]}}}' > "$D/work/engine.json"
docker run -d --name loom-exp-engine-iso2 --privileged -e DO_NOT_TRACK=1 -v "$D/work/engine.json:/etc/dagger/engine.json:ro,z" -v "$D/work/ca:/usr/local/share/ca-certificates:ro,z" -v loom-exp-engine-iso2-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 6
export DAGGER_ENGINE=container://loom-exp-engine-iso2
echo "H1. An exec with --insecure-root-capabilities:"
out=$(step "--insecure-root-capabilities" inside.sh | head -3); if [ -n "$out" ]; then echo "$out"; else echo "   refused: $(grep -o '[a-z.]* is not allowed' "$D/work/dagger.log" | tail -1)"; fi
echo "H2. RUN --network=host:";   build host
echo "H3. An ordinary exec still works:";   step "" inside.sh | sed -n 2,3p
echo "H4. The certificate authority:"
N=$((N+1)); dagger -c "container | from alpine:3.22 | with-file /want.crt \$(host | file $D/work/ca/loom-exp.crt) | with-file /s.sh \$(host | file $D/steps/ca.sh) | with-env-variable TRY $N-$(date +%s) | with-exec sh /s.sh | stdout" 2>>"$D/work/dagger.log" | sed 's/^/   /'
