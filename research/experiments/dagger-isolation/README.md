# PROTOTYPE: what a Dagger container is, and ways around its shortcomings

Throwaway code that answers a question for the design of Loom. It is evidence, not product code. Written and run on 2026-12-21, with Dagger v1.0.0-beta.28, Docker 29.10.1 and Podman 6.2.0. It calls no model.

## Question

What does Dagger do to isolate a container and to limit its network? Where it falls short, is there a way around?

The answer, with what was read in Dagger's source, is in the research note [Dagger: isolation and networking](../../dagger-isolation-and-networking.md).

## Two scripts

`run.sh` looks at Dagger as it is. Full output: `outcome.txt`.

| Part | What it tries |
| --- | --- |
| A, B, C | What the engine and a container are: account, rights, filter, namespaces, limits, devices. Once as Dagger starts a container, once with the widest rights. |
| D | Two runs at the same time: can a container of one reach a container of the other? |
| E | A cache volume that one run writes and the next reads. |
| F | A container asks Dagger's own API for files, a variable and a port of this computer. |
| G | A build file that asks for no network, and for the network of the engine itself. |
| H | An engine with a config file: the security switch, and one more certificate authority. |

`ways.sh` tries the ways around. Full output: `outcome-ways.txt`. It uses the door of [closed-build](../closed-build/).

| Part | What it tries |
| --- | --- |
| 1 | A closed network on which this computer has no address, a door with two legs, and an engine with the security switch. |
| 2 | A registry mirror in place of the proxy setting. |
| 3 | A memory limit on the whole engine. |
| 4 | The engine in a container of an ordinary account, with Podman. |

## Run

```
sh run.sh
sh ways.sh
```

They need docker, go, python3, git, openssl and the dagger CLI. Part 4 of `ways.sh` needs podman. Each takes about a minute and a half. Both start engines of their own and remove them at the end. The engine that other work uses is not touched.

While they run, small web servers listen on this computer, on ports 18093 and 18095. They serve one file with the word "hello".

The dagger commands run in a small git repo under `work/`, so the file `dagger.lock` that dagger writes lands there.

## Outcome

| What was tried | Result |
| --- | --- |
| A container as Dagger starts it | Root, 14 of 41 rights, a filter on kernel calls, no limit on memory or processes, the same set of accounts as this computer |
| Two runs at once | A container of one found a container of the other and read what it served |
| A cache volume | The second run read what the first wrote |
| Dagger's own API, from a container | No file, variable or port of this computer. The container's own files only. |
| A build file with `RUN --network=none` | No network at all |
| A build file with `RUN --network=host` | The network of the engine itself, and the internet |
| The security switch | Refuses the widest rights and the network of the engine. An ordinary container still works. |
| A certificate authority in the engine | Trusted inside a container |
| A closed network with no address of this computer | A step built through the door and reached no server of this computer |
| A registry mirror | The engine pulled through it, and a container held no proxy address |
| A memory limit on the engine | A step that ate memory was stopped, and the next step ran |
| The engine with Podman, as an ordinary account | A step ran. Root in it is the ordinary account on this computer. |

## Not tested

- A module of Loom with the security switch on, and on the engine with Podman.
- A model call on any of these engines.
- A setup file for the network that replaces the engine's own.
- The engine inside a small virtual machine.
- Whether one session can reach the result of another by its number.
