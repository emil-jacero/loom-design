#!/bin/sh
# PROTOTYPE. Inside a container with a cache volume at /c: write a note, or read it.
case "$1" in
write) echo "a note of the first run" > /c/note; echo "wrote a note" ;;
read)  if [ -f /c/note ]; then echo "reads: $(cat /c/note)"; else echo "finds nothing"; fi ;;
esac
