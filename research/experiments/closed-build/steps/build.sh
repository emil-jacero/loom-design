#!/bin/sh
# PROTOTYPE. Runs inside a Dagger container: a small build that reads packages from outside.
# $1 is what to try: apk, pip or other.
case "$1" in
apk)   # a system package, from the package server of the image
  if apk add --no-cache git >/tmp/out 2>&1; then echo "apk add git:                            worked ($(git --version))"; else echo "apk add git:                            failed: $(tail -1 /tmp/out)"; fi ;;
pip)   # a Python package and what it needs, from the package index
  if pip install --no-cache-dir --disable-pip-version-check -q requests==2.32.3 >/tmp/out 2>&1; then echo "pip install requests:                   worked ($(python -c 'import requests; print(requests.__version__)'))"; else echo "pip install requests:                   failed: $(tail -1 /tmp/out | cut -c1-120)"; fi ;;
other) # a host that nobody granted
  if wget -q -T 8 -O /dev/null https://example.com 2>/tmp/out; then echo "a page on a host with no grant:         answered"; else echo "a page on a host with no grant:         refused ($(tail -1 /tmp/out | cut -c1-80))"; fi ;;
esac
