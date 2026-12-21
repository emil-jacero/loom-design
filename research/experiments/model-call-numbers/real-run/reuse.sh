#!/bin/sh
# PROTOTYPE. Seven real runs of the changed step, through a local proxy on port 3000. IT CALLS A MODEL 21 times.
# It needs the same folder as run.sh. Question: do separate runs read what another run put into the prompt cache?
S=$(cd "$(dirname "$0")" && pwd); N=loom-exp-engine-real
trap 'docker rm -f $N >/dev/null 2>&1; docker volume rm $N-cache >/dev/null 2>&1' EXIT
docker run -d --name $N --privileged -v $N-cache:/var/lib/dagger registry.dagger.io/engine:v1.0.0-beta.28 >/dev/null; sleep 6
cd "$S/engine"; export DAGGER_ENGINE=container://$N DAGGER_NO_NAG=1 DO_NOT_TRACK=1
rm -rf "$S/reuse"; mkdir -p "$S/reuse"
# The same flaw with another name of the program is another text of the same length.
sed 's/Lanternfish/Cuttlefish/g; s/EXAMPLE-0001/EXAMPLE-0002/' ../question.json > "$S/reuse/other.json"
sed 's/Lanternfish/Hammerfish/g; s/EXAMPLE-0001/EXAMPLE-0003/' ../question.json > "$S/reuse/new.json"
one() { # name, question file. Each run has its own store and its own loom process.
  mkdir -p "$S/reuse/$1"; LOOM_HOME=$S/reuse/$1 ../loom start cve "$(cat "$2")" >/dev/null
  LOOM_HOME=$S/reuse/$1 ANTHROPIC_BASE_URL=http://localhost:3000 ANTHROPIC_API_KEY=placeholder timeout 150 ../loom serve --drain --timeout 2m
  LOOM_HOME=$S/reuse/$1 ../loom status | tail -1
}
one 1-warmup ../question.json
# Stop here when the warmup got no answer.
LOOM_HOME=$S/reuse/1-warmup ../loom status | grep -q delivered || { echo "the warmup failed, stopped"; exit 1; }
one 2-repeat ../question.json
one 3-parallel-a ../question.json & one 3-parallel-b ../question.json & wait
one 4-other-flaw "$S/reuse/other.json"
one 5-cold-a "$S/reuse/new.json" & one 5-cold-b "$S/reuse/new.json" & wait
