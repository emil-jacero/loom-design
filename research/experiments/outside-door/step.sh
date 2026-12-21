#!/bin/sh
# PROTOTYPE. What a step does inside its Dagger container. It knows the door by
# the name "door" and holds two things: its address at the door and plain git.
export GIT_TERMINAL_PROMPT=0
try() { if "$@" >/tmp/out.txt 2>&1; then echo "   worked"; else echo "   failed: $(grep -m1 -i 'the door\|error\|fatal' /tmp/out.txt | cut -c1-170)"; fi; }
echo "== In the container. Launch A: clone, commit, push a branch"
try git clone -q http://door:18080/launch/tok-A/forge/demo.git /work/a
cd /work/a && echo "work from a Dagger container" > dagger.txt && git add . && git -c user.name="loom-agent[bot]" -c user.email=agent@loom.invalid commit -q -m "add the work of the step in Dagger

Loom-Run: r1
Co-Authored-By: Owner <owner@example.invalid>"
try git push -q origin HEAD:refs/heads/agent/dagger
echo "== In the container. Launch B: clone, then try to push"
try git clone -q http://door:18080/launch/tok-B/forge/demo.git /work/b
cd /work/b && echo x > x.txt && git add . && git -c user.name=b -c user.email=b@loom.invalid commit -q -m b
try git push -q origin HEAD:refs/heads/agent/b
echo "== In the container. Launch A tries to delete the branch"
cd /work/a; try git push -q origin --delete agent/dagger
echo "== In the container. What the step holds"
echo "   variables that look like a secret: $(env | grep -ci 'secret\|token\|password')"
echo "   the address of the remote: $(git -C /work/a remote get-url origin)"
echo "== In the container. Is the network open besides the door?"
if wget -q -T 8 -O /tmp/e.html http://example.com 2>/dev/null; then echo "   yes: a page on the internet answered ($(wc -c < /tmp/e.html) bytes)"; else echo "   no answer from the internet"; fi
if wget -q -T 4 -O /dev/null http://127.0.0.1:18081/_stats 2>/dev/null; then echo "   the forge on the host answered directly"; else echo "   the forge on the host cannot be reached directly"; fi
