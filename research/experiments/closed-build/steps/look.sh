#!/bin/sh
# PROTOTYPE. Runs inside a Dagger container and says what it holds and what it can reach with no proxy.
ok() { if "$@" >/dev/null 2>&1; then echo yes; else echo no; fi; }
echo "proxy variables that the container was given:"
env | grep -i '_proxy=' | sed -e 's/tok-[a-z]*/<token of &>/' -e 's/^/   /' | sort
echo "a name on the internet resolves:        $(ok nslookup -timeout=3 example.com)"
echo "an address on the internet answers:     $(ok nc -z -w 3 1.1.1.1 443)"
