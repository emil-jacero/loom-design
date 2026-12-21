#!/bin/sh
# PROTOTYPE. Runs inside a Dagger container and says what the container is and what it may do.
ok() { if "$@" >/dev/null 2>&1; then echo yes; else echo no; fi; }
st() { awk -v k="$1:" '$1==k{print $2}' /proc/self/status; }
echo "runs as user:                           $(id -u)"
echo "capabilities (CapEff):                  $(st CapEff)"
echo "seccomp mode (2 means a filter):        $(st Seccomp)"
echo "no new privileges:                      $(st NoNewPrivs)"
echo "kernel:                                 $(uname -r)"
echo "namespaces:                             $(for n in cgroup ipc mnt net pid user uts; do printf '%s=%s ' $n "$(readlink /proc/self/ns/$n | tr -dc 0-9)"; done)"
echo "processes it can see:                   $(ls /proc | grep -c '^[0-9]')"
echo "memory limit:                           $(cat /sys/fs/cgroup/memory.max 2>/dev/null || echo unreadable)"
echo "cpu limit:                              $(cat /sys/fs/cgroup/cpu.max 2>/dev/null || echo unreadable)"
echo "limit on processes:                     $(cat /sys/fs/cgroup/pids.max 2>/dev/null || echo unreadable)"
echo "can mount a file system:                $(ok mount -t tmpfs none /mnt)"
echo "can make a device node:                 $(ok mknod /tmp/n c 1 3)"
echo "can change a kernel setting:            $(ok sh -c 'echo 1 > /proc/sys/net/ipv4/ip_forward')"
echo "can load a firewall rule:               $(apk add --no-cache iptables >/dev/null 2>&1; ok iptables -L)"
echo "can read the kernel log:                $(ok dmesg)"
echo "devices:                                $(ls /dev | tr '\n' ' ')"
echo "its address, and its way out:           $(ip -4 -o addr show 2>/dev/null | awk '$2!="lo"{print $4}' | tr '\n' ' ') $(ip route | awk '/default/{print $3}')"
G=$(ip route | awk '/default/{print $3}')
echo "ports of the engine that answer:        $(for p in 22 53 80 1234 2375 8080 9000; do nc -z -w 1 $G $p 2>/dev/null && printf '%s ' $p; done)"
echo "variables of Dagger:                    $(env | grep -o '^DAGGER[A-Z_]*\|^_DAGGER[A-Z_]*' | tr '\n' ' ')"
