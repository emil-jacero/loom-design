#!/bin/sh
# PROTOTYPE. Inside a container: is the certificate /want.crt among the authorities that the container trusts?
L=$(sed -n 3p /want.crt)
if grep -q -F "$L" /etc/ssl/certs/ca-certificates.crt 2>/dev/null || grep -rq -F "$L" /etc/ssl/certs /etc/pki 2>/dev/null; then echo "the container trusts the authority of the engine: yes"; else echo "the container trusts the authority of the engine: no"; fi
