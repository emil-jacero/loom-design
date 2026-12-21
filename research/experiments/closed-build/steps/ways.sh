#!/bin/sh
# PROTOTYPE. Inside a step: ways around its own list of hosts. $1 is the door, as address:port.
code() { wget -q -T 8 -O /dev/null "$@" 2>&1 | grep -o 'HTTP/1.1 [0-9]*' | head -1; }
say() { case "$2" in *403*|*407*) echo "$1 refused by the door (${2#HTTP/1.1 })";; *502*) echo "$1 let through, but the door failed";; *) echo "$1 reached";; esac; }
echo "holds the engine's token:                          $(if env | grep -q tok-engine; then echo yes; else echo no; fi)"
case "$2" in
own)   # the step has its own address at the door
  say "a host that only the engine was granted:          " "$(code https://ghcr.io/v2/)"
  say "a granted host, asked with no token:              " "$(env -u HTTP_PROXY -u HTTPS_PROXY -u https_proxy http_proxy=http://$1 wget -q -T 8 -O /dev/null https://pypi.org/simple/requests/ 2>&1 | grep -o 'HTTP/1.1 [0-9]*' | head -1)"
  say "a granted host, asked with its own token:         " "$(code https://pypi.org/simple/requests/)"
  if env -u http_proxy -u HTTP_PROXY wget -q -T 5 -O /dev/null "http://${1%:*}:18093/hello.txt" 2>/dev/null; then echo "another server of this computer, on all addresses:  reached"; else echo "another server of this computer, on all addresses:  no answer"; fi ;;
engine) # the step was given nothing, so it has what the engine gives every container
  say "a host that only the engine was granted:          " "$(code https://ghcr.io/v2/)" ;;
esac
