# PROTOTYPE. A build step that asks for the network of the engine itself.
FROM alpine:3.22
RUN --network=host (echo "interfaces: $(ls /sys/class/net | tr '\n' ' ')"; echo "addresses: $(ip -4 -o addr show | awk '{print $2"="$4}' | tr '\n' ' ')"; if wget -q -T 5 -O /dev/null http://example.com 2>/dev/null; then echo "a page on the internet: answered"; else echo "a page on the internet: no answer"; fi) > /out.txt
