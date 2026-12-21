# Closing the network of a Dagger container

This is a research note, not a design. It answers one question that two other notes left open, [Secrets and the gateway](secrets-and-gateway.md) and [Identity](identity.md):

> Can a container that Dagger runs be kept from reaching anything but one door?

The proposal for identity rests on it. A step holds no credential, so a call that goes around the door carries nothing of worth. But a step works on private code, and a container with an open network can send that code anywhere.

## The short answer

- **Yes, on one computer, in two ways.** In both, a container reached the door and nothing else on the internet.
- **Dagger has no switch for it.** Nothing in its API closes the network of a container, and nothing in its documents does. Both ways work on the engine, from outside Dagger.
- **The first way is one firewall rule inside the engine.** It is cheap, and the engine can still pull images. It leaves two holes, and both were seen.
- **The second way is an engine on a network with no way out.** It closes everything. Its price is that the engine cannot pull an image or fetch a package any more.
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

The price is that the engine cannot pull an image and cannot fetch a package. Every module of a workflow needs a base image, and many builds install packages. On such an engine, all of that has to come through the kernel too: as files, or from a mirror that the door offers. That was not tried.

## What this means for Loom

This part is the view of this note. Nothing in it is decided.

- **"All outside data through one door" can be made true on one computer.** It does not have to wait for a cluster.
- **Loom has to own its engine.** Both ways need an engine that Loom starts or prepares itself. The engine that the Dagger command starts by itself is open, and the rule of the first way is gone when the engine starts again.
- **Dagger's own API is a door as well.** Whatever is done about the network, a command that a model chose must not hold the token. A module's own code needs the API, because that is how a module works. So the line runs between the code of a module, which an author wrote, and a command that a model chose.
- **The first way fits milestone 5.** One rule and one flag give what the milestone asks for: a call to a host that the workflow did not name is refused. The leak through names stays, and it should be written down as known.
- **The second way is the stronger target.** It needs the door to serve images and packages, which is new work. It also fits the plan for teams, where each run gets an engine of its own.

## What is still open

- Whether a build that fetches packages can work on an engine with no way out, with a mirror at the door.
- Whether a model call still works on a closed engine. This needs a run that calls a model.
- How the leak through names is closed in the first way.
- Whether two containers of one engine can reach each other. They share one private range.
- Whether the rule holds in later versions. The range of addresses and the name of the chain are inner parts of the engine, and no document promises them.
- Whether a module can be made to turn Dagger's own API off for every command it runs, or whether Loom has to check it.

## How this was made

- Run on 2026-12-21 on one Linux computer, with Dagger v1.0.0-beta.28 and Docker. The code and the full output are in [research/experiments/closed-network](https://github.com/emil-jacero/loom-design/tree/main/research/experiments/closed-network).
- The options of Dagger's API were read from the help of the installed command. Its documents were searched on the same day. The page on self-hosting was read, and it has nothing on the network of a container. Two older pages on the engine's settings could not be opened.
- No model was called.
