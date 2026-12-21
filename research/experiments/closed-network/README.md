# PROTOTYPE: closing the network of a Dagger container

Throwaway code that answers one question for the design of Loom. It is evidence, not product code. Written and run on 2026-12-21, with Dagger v1.0.0-beta.28.

## Question

Can a container that Dagger runs be kept from reaching anything but one door on this computer?

## Setup

- `probe.sh` runs inside a container and says what it can reach: a name, a page and an address on the internet, the door, and whether it holds a token for Dagger's own API.
- `around.sh` runs inside a container and asks Dagger's own API to fetch a page for it.
- The door is a small web server on this computer, bound to the local address. A container reaches it as a host service of Dagger.
- `run.sh` starts two Dagger engines of its own, so the engine that other work uses is not touched. It removes them at the end.

## Run

```
sh run.sh
```

It needs docker, python3 and the dagger CLI.

A Dagger command can leave a file `dagger.lock` at the root of the repo that it runs in. Delete it after the run.

## Outcome

Full output: `outcome.txt`. What it means for Loom is in the research note [Closing the network of a Dagger container](../../network-of-a-dagger-container.md).

| | An engine as Dagger starts it | With one firewall rule in the engine | An engine on a network with no way out |
| --- | --- | --- | --- |
| A name on the internet resolves | yes | yes | no |
| A page on the internet answers | yes | no | no |
| An address on the internet answers | yes | no | no |
| The door answers | yes | yes | yes |
| The engine can pull an image | yes | yes | no |
| Dagger's own API fetches a page for the step | not tried | yes, unless the exec has `--disable-dagger-in-dagger` | no |

The firewall rule, run inside the engine container:

```
iptables -I CNI-ADMIN -s 10.87.0.0/16 ! -d 10.87.0.0/16 -j DROP
```

## Not tested

- A build that fetches packages, on the engine with no way out. Tried later the same day, in [closed-build](../closed-build/): it works when the engine is given one door.
- A model call on either closed engine.
- Whether two containers of one engine can reach each other.
- Whether the rule and the subnet stay the same in a later version of Dagger.
