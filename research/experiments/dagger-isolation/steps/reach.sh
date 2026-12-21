#!/bin/sh
# PROTOTYPE. Inside a container: does a web server at the address $1, port 18093, answer? The address is not printed.
if env -u http_proxy -u HTTP_PROXY wget -q -T 4 -O /dev/null "http://$1:18093/hello.txt" 2>/dev/null; then echo "a server of this computer that listens on all addresses: reached"; else echo "a server of this computer that listens on all addresses: no answer"; fi
