#!/bin/sh
# PROTOTYPE. One real run of a copy of loom-engine, through a local proxy on port 3000. IT CALLS A MODEL three times.
# Before it, beside this script: engine/ (a copy of loom-engine with step.patch applied, as a git repo),
# loom (built from it with `go build -o ../loom ./cmd/loom`) and question.json (the output of question.py).
S=$(cd "$(dirname "$0")" && pwd); N=loom-exp-engine-real
trap 'docker rm -f $N >/dev/null 2>&1; docker volume rm $N-cache >/dev/null 2>&1' EXIT
docker run -d --name $N --privileged -v $N-cache:/var/lib/dagger registry.dagger.io/engine:v1.0.0-beta.28 >/dev/null; sleep 6
cd "$S/engine"; export LOOM_HOME=$S/home DAGGER_ENGINE=container://$N DAGGER_NO_NAG=1 DO_NOT_TRACK=1; mkdir -p $LOOM_HOME
../loom check cve && ../loom start cve "$(cat ../question.json)" && \
ANTHROPIC_BASE_URL=http://localhost:3000 ANTHROPIC_API_KEY=placeholder timeout 540 ../loom serve --drain --timeout 8m; echo "serve ended with $?"
../loom status
