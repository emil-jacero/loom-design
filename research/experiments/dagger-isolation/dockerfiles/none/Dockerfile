# PROTOTYPE. A build step that asks for no network at all.
FROM alpine:3.22
RUN --network=none (echo "interfaces: $(ls /sys/class/net | tr '\n' ' ')"; if wget -q -T 5 -O /dev/null http://example.com 2>/dev/null; then echo "a page on the internet: answered"; else echo "a page on the internet: no answer"; fi) > /out.txt
