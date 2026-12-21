#!/bin/sh
# PROTOTYPE. Inside a container: say the own address and listen on port 9000 for a while.
echo "listening at $(ip -4 -o addr show | awk '$2!="lo"{print $4}' | cut -d/ -f1)"
timeout 40 nc -lk -p 9000 -e echo "hello from the other run" 2>/dev/null; echo "stopped listening"
