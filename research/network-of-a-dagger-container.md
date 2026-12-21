# Closing the network of a Dagger container

This is a research note, not a design. A later note looks at the whole of Dagger's isolation and networking, and corrects one point of this one: [Dagger: isolation and networking](dagger-isolation-and-networking.md).

It answers one question that two other notes left open, [Secrets and the gateway](secrets-and-gateway.md) and [Identity](identity.md):

> Can a container that Dagger runs be kept from reaching anything but one door?

The proposal for identity rests on it. A step holds no credential, so a call that goes around the door carries nothing of worth. But a step works on private code, and a container with an open network can send that code anywhere.

## The short answer

- **Yes, on one computer, in two ways.** In both, a container reached the door and nothing else on the internet.
- **Dagger has no switch for it.** Nothing in its API closes the network of a container, and nothing in its documents does. Both ways work on the engine, from outside Dagger.
- **The first way is one firewall rule inside the engine.** It is cheap, and the engine can still pull images. It leaves two holes, and both were seen.
- **The second way is an engine on a network with no way out.** It closes everything. Its price is that the engine cannot pull an image or fetch a package any more.
- **That price can be paid.** A second experiment gave the engine one door. Images, packages and a real module of Loom then worked, and nothing else was reached. It is in [A build on the engine with no way out](#a-build-on-the-engine-with-no-way-out).
- **There is a second way around that is not the network.** By default, a command in a container can call Dagger's own API, and the engine then fetches a page for it. This has to be closed for itself.

## What was tried

A small script ran inside a container and tried to reach four things: a name on the internet, a page, an address, and the door. The door was a web server on the same computer. A container reaches it as a host service of Dagger, which is how a step would reach the kernel.

Two engines were started for the test, so the engine that other work uses was not touched.

| | An engine as Dagger starts it | With one firewall rule in the engine | An engine on a network with no way out |
| --- | --- | --- | --- |
| A name on the internet resolves | yes | yes | no |
| A page on the internet answers | yes | no | no |
| An address on the internet answers | yes | no | no |
| The door answers | yes | yes | yes |
| The engine can pull an image | yes | yes | no |
| Dagger's own API fetches a page for the step | not tried | yes, unless it is turned off for the command | no |

## The first way: one rule in the engine

The engine runs in a container of its own, and it gives each container that it runs an address in one private range. Its network plugin leaves an empty chain of firewall rules for an administrator. One rule in that chain drops everything that comes from a container and wants to leave the private range.

After the rule, a container reaches the engine and what the engine binds to it, such as the door. It reaches nothing else. The engine itself is not touched by the rule, so it still pulls images.

Two holes are left.

- **Names still resolve.** A container asks the engine for a name, and the engine asks the internet. A step can put data into the names it asks for. This is a slow way out, but it is one.
- **Dagger's own API.** In the version that was tested, a command in a container holds a token for the API of its session, by default. With it, the step asked the engine to fetch a page, and got it: the closed network was walked around. A flag on the command, `--disable-dagger-in-dagger`, takes the token away, and the same try then failed.

## The second way: an engine with no way out

The engine was started on a network that has no route to the outside. Then nothing leaves: no page, no address, no name, and the engine's own API cannot fetch either.

The door still answered. A host service does not use the network of the engine. It travels through the connection of the client that started the work, which in Loom is the kernel. An image was handed in the same way, as a file, and the container ran from it.

The price is that the engine cannot pull an image and cannot fetch a package. Every module of a workflow needs a base image, and many builds install packages. On such an engine, all of that has to come through the kernel too. The next part tries it.

## A build on the engine with no way out

The owner chose this experiment on 2026-12-21. It asks: can a build work on such an engine, when images and packages come through one door? It calls no model.

**What was built.** A door of about 170 lines of Go. It is a forward proxy: a caller asks it for a host, and it passes the call on when the host is on the list of that caller. A caller is known by a token. An encrypted call stays encrypted from end to end, so this door sees the host and the size of a call, and not its content.

The door listens on the one address that the computer has on the closed network. The engine is told that address through Dagger's own proxy setting, two variables on the engine. A step gets its own address at the door through the same two variables on its container.

**What happened.**

| What was tried | Result |
| --- | --- |
| The engine pulls an image | Worked, through the door |
| A container asks for a name or an address on the internet | No answer. Not even a name resolves. |
| A step installs a system package and a Python package | Worked, in the name of the step |
| A step asks for a host that it was not granted | Refused by the door |
| A real module of Loom is called as the kernel calls it | Worked, and no slower than on an open engine |
| A step asks the door with no token | Refused |

**What it shows.**

- **The price can be paid, and it is small.** Nothing in a build was changed. The package tools read the two variables by themselves.
- **The leak through names is closed.** A container resolves no name at all. It hands the name of the host to the door, and the door resolves it.
- **The door knows who reads.** Each call is in its journal with the caller, the host and the size.
- **It uses no inner part of the engine.** The first way rests on the name of a firewall chain and on a range of addresses that no document promises. This way rests on a Docker network and on a setting of Dagger.

**What it found on the way.**

- **The engine gives its own address at the door to every container.** A container that is given nothing holds the engine's token, and reaches every host that the engine may reach. Dagger passes its proxy setting "from the engine to all containers". A step that got its own address did not hold the engine's token.
- **The build of a module runs in the engine's name.** The door cannot tell the engine from a module that is being built.
- **Dagger's own API stays a way around, a narrow one.** The engine fetched a page for a step, but only from a host on the engine's own list. The flag that takes the token away closed it.
- **A container can reach other servers of the computer.** The closed network keeps a container from the internet. It does not keep it from the computer that it runs on. A server there that listens on all addresses answered.
- **This door keeps no copy of what was read.** It sees a host and a size. A capture needs a door that opens the call, or a mirror.

The code and the full output are in [research/experiments/closed-build](https://github.com/emil-jacero/loom-design/tree/main/research/experiments/closed-build).

## What this means for Loom

This part is the view of this note. Nothing in it is decided.

- **"All outside data through one door" can be made true on one computer.** It does not have to wait for a cluster.
- **Loom has to own its engine.** Both ways need an engine that Loom starts or prepares itself. The engine that the Dagger command starts by itself is open, and the rule of the first way is gone when the engine starts again.
- **Dagger's own API is a door as well.** Whatever is done about the network, a command that a model chose must not hold the token. A module's own code needs the API, because that is how a module works. So the line runs between the code of a module, which an author wrote, and a command that a model chose.
- **The second way fits milestone 5, and it is the better one.** The first version of this note gave the first way to milestone 5 and called the second a later target. After the second experiment that is turned around. The second way closes more, leaks no names, and rests on nothing that is hidden inside the engine. It gives what the milestone asks for: a call to a host that the workflow did not name is refused.
- **The door has two forms.** For an outside system with a credential, a tool calls an address of the door, and a connector names the act. For a read that needs no credential, such as a package, the door passes a call on by its host. The first form sees the act. The second sees the host only.
- **Loom has to give every step its own address at the door.** If it does not, a step acts in the engine's name.
- **The computer itself needs a rule.** A container must reach the door and no other server of the computer.

## What is still open

- How a container is kept from the other servers of the computer: a rule on the computer, or a door that is a container with two networks.
- Whether the engine should read from a mirror at the door and not through the proxy setting, so that it has no token that a container could hold.
- What the door keeps of a read that it only passes on. Playback wants to know what a run read.
- Whether a build in Go, Node or Rust works the same way. Only Alpine and Python packages were tried.
- Whether a model call still works on a closed engine. This needs a run that calls a model.
- How the leak through names is closed in the first way. The second way has no such leak.
- Whether two containers of one engine can reach each other. They share one private range.
- Whether the rule holds in later versions. The range of addresses and the name of the chain are inner parts of the engine, and no document promises them.
- Whether a module can be made to turn Dagger's own API off for every command it runs, or whether Loom has to check it.

## How this was made

- Run on 2026-12-21 on one Linux computer, with Dagger v1.0.0-beta.28 and Docker. The code and the full output are in [research/experiments/closed-network](https://github.com/emil-jacero/loom-design/tree/main/research/experiments/closed-network).
- The build on the closed engine was run on the same day, three times from nothing, with the same results. The module of Loom was `modules/snapshot` of loom-engine, copied and not changed.
- Dagger's proxy setting is quoted from [pull request 7255](https://github.com/dagger/dagger/pull/7255) of Dagger, which was read. Its page in Dagger's documents could not be opened.
- The options of Dagger's API were read from the help of the installed command. Its documents were searched on the same day. The page on self-hosting was read, and it has nothing on the network of a container. Two older pages on the engine's settings could not be opened.
- No model was called.
