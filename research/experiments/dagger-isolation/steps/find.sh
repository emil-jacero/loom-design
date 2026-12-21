#!/bin/sh
# PROTOTYPE. Inside a container: look for another container of the same engine that listens on port 9000.
ME=$(ip -4 -o addr show | awk '$2!="lo"{print $4}' | cut -d/ -f1)
for i in $(seq 2 254); do ( a=10.87.0.$i; [ "$a" != "$ME" ] && nc -z -w 2 $a 9000 2>/dev/null && echo "$a" >> /tmp/found ) & done; wait
if [ -s /tmp/found ]; then a=$(head -1 /tmp/found); echo "found a container of another run at $a, and it said: $(nc -w 2 $a 9000 </dev/null)"; else echo "found no other container"; fi
