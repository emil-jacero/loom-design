#!/bin/sh
# PROTOTYPE. Runs inside a Dagger container and says what it can reach.
ok() { if "$@" >/dev/null 2>&1; then echo yes; else echo no; fi; }
echo "a name on the internet resolves:        $(ok nslookup -timeout=4 example.com)"
echo "a page on the internet answers:         $(ok wget -q -T 6 -O /dev/null http://example.com)"
echo "an address on the internet answers:     $(ok nc -z -w 4 1.1.1.1 443)"
echo "the door answers (a host service):      $(ok wget -q -T 6 -O /dev/null http://door:18090/hello.txt)"
echo "holds a token of Dagger's own:          $(if env | grep -q '^DAGGER_SESSION_TOKEN='; then echo yes; else echo no; fi)"
echo "its own address:                        $(ip -4 -o addr show 2>/dev/null | awk '$2!="lo"{print $4}' | tr '\n' ' ')"
echo "its way out:                            $(ip route 2>/dev/null | awk '/default/{print $3}')"
