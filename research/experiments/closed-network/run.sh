#!/bin/sh
# PROTOTYPE. Can the network of a Dagger container be closed to everything but one door?
# It starts two Dagger engines of its own, so the engine that other work uses is not touched,
# and removes them at the end. Needs docker, python3 and the dagger CLI of the same version
# as the engine image. Usage: sh run.sh
D=$(cd "$(dirname "$0")" && pwd); cd "$D"; mkdir -p work
V=$(dagger version | awk '/version:/{print $2}'); IMG=registry.dagger.io/engine:$V
export DAGGER_NO_NAG=1
clean() {
  [ -n "$DOOR" ] && kill "$DOOR" 2>/dev/null
  docker rm -f loom-exp-engine loom-exp-engine-closed >/dev/null 2>&1
  docker network rm loom-exp-closed >/dev/null 2>&1
  docker volume rm loom-exp-engine-cache loom-exp-engine-closed-cache >/dev/null 2>&1
}
trap clean EXIT; clean
echo hello > work/hello.txt
( cd work && exec python3 -m http.server 18090 --bind 127.0.0.1 >/dev/null 2>&1 ) & DOOR=$!
N=0
probe() { # $1: where the image comes from, $2: flags of the exec, $3: the script
  N=$((N+1))
  dagger -c "container | $1 | with-service-binding door \$(host | service 18090:18090) | with-file /s.sh \$(host | file ./$3) | with-env-variable TRY $N-$(date +%s) | with-exec $2 sh /s.sh | stdout" 2>>work/dagger.log | sed 's/^/   /'
}
echo "dagger $V"
echo
echo "== A. An engine as Dagger starts it"
docker run -d --name loom-exp-engine --privileged -v loom-exp-engine-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 5
export DAGGER_ENGINE=container://loom-exp-engine
echo "A1. Nothing changed:"; probe "from alpine:3.22" "" probe.sh
echo "A2. The exec with --disable-dagger-in-dagger:"; probe "from alpine:3.22" "--disable-dagger-in-dagger" probe.sh
echo
echo "== B. The same engine, with one firewall rule in the chain that the engine leaves for an admin"
docker exec loom-exp-engine iptables -I CNI-ADMIN -s 10.87.0.0/16 ! -d 10.87.0.0/16 -j DROP
echo "   $(docker exec loom-exp-engine iptables -S CNI-ADMIN | tail -1)"
echo "B1. The probe:"; probe "from alpine:3.22" "--disable-dagger-in-dagger" probe.sh
echo "B2. Can the engine itself still pull an image?"
echo "   $(dagger -c 'container | from busybox:1.37 | with-exec echo yes | stdout' 2>>work/dagger.log | tail -1)"
echo "B3. A step asks Dagger's own API to fetch a page for it:"; probe "from alpine:3.22" "" around.sh
echo "B4. The same, with --disable-dagger-in-dagger:"; probe "from alpine:3.22" "--disable-dagger-in-dagger" around.sh
echo
echo "== C. An engine on a network with no way out"
docker network create --internal loom-exp-closed >/dev/null
docker run -d --name loom-exp-engine-closed --network loom-exp-closed --privileged -v loom-exp-engine-closed-cache:/var/lib/dagger "$IMG" >/dev/null; sleep 5
export DAGGER_ENGINE=container://loom-exp-engine-closed
docker pull -q alpine:3.22 >/dev/null 2>&1; docker save alpine:3.22 -o work/alpine.tar
echo "C1. Can the engine pull an image?"
if timeout 90 dagger -c 'container | from busybox:1.37 | with-exec echo yes | stdout' >work/c1.txt 2>>work/dagger.log && grep -q yes work/c1.txt; then echo "   yes"; else echo "   no"; fi
echo "C2. The image handed in as a file, then the probe:"; probe "import \$(host | file ./work/alpine.tar)" "" probe.sh
echo "C3. A step asks Dagger's own API to fetch a page for it:"; probe "import \$(host | file ./work/alpine.tar)" "" around.sh
