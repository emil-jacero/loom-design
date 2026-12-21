# Dagger: isolation and networking

This is a research note, not a design. It answers a question of the owner from 2026-12-21:

> What can Dagger do to isolate a container and to limit its network? And where it falls short, is there a way around?

Loom runs every step as a container of [Dagger](https://dagger.io). The design of [identity and the gateway](../docs/identity-and-the-gateway.md) rests on what such a container can reach. Two earlier notes tried single points: [Closing the network of a Dagger container](network-of-a-dagger-container.md) and the experiment on [the outside door](identity.md#the-experiment-on-the-door). This note looks at the whole.

Everything here is about Dagger v1.0.0-beta.28, the version that Loom uses. Its source was read, and the points that matter were tried on engines that were started for the test.

## The short answer

- **Dagger has isolation built in, in two layers, and both held when they were tried.**
  - **A container.** A step has its own view of files, processes and network, a short list of rights, and a filter on what it may ask the kernel. It could not mount a file system, change a kernel setting or load a firewall rule.
  - **Dagger's own sandbox.** A step gets nothing of the computer that started the work, unless it is handed over as an argument: no file, no variable, no secret, no port. A container that asked for them got none.
- **This isolation is made to protect the computer and its secrets from the code of a step.** It is not made to limit where a step may send data, how much it may use, or to keep two runs on one engine apart. Those three are what Loom also needs, and they are the gaps below.
- **Dagger has no fence for the network of one container.** Every container gets the same open network. No setting, for a call or for the engine, gives one container less. A build tool has a reason for this: a build fetches images and packages.
- **Dagger sets no limit on memory, processors or the number of processes** of a container.
- **Two runs on one engine are not kept apart.** Their containers can reach each other over the network, and a cache volume of one run can be read by the next.
- **By default a command in a container can call Dagger's own API.** In this version that is on unless a call turns it off. It does not reach the files or the secrets of the computer that started the work. It does let a step start more containers, fetch pages and build images.
- **Dagger gives several things that help.** A setting for a proxy, a setting for registry mirrors, certificate authorities that the engine puts into every container, and one switch that refuses the widest rights.
- **Every shortcoming that matters for one person on one computer has a way around, and each was tried.** All of them work on the engine as a whole, from outside. None needs a change to Dagger.
- **One shortcoming has no way around on one computer:** all steps share one kernel. A flaw in the kernel is a way out for a step. The answer to that is a small virtual machine around the engine, which earlier research looked at and nobody has tried.

## How Dagger runs a step

```mermaid
flowchart LR
    subgraph PC["This computer, one kernel"]
        K["Kernel of Loom, and the dagger command"]
        subgraph EN["Engine: one container with all rights"]
            E["Engine process"]
            D["Name server"]
            subgraph BR["One network for all containers"]
                C1["Container of a step"]
                C2["Container of another step or run"]
            end
            E -->|"starts"| C1
            E -->|"starts"| C2
            C1 <-->|"can reach"| C2
            C1 --> D
        end
        K -->|"one session for each call"| E
        C1 -.->|"Dagger's own API, unless turned off"| E
    end
    BR -->|"open, as Dagger starts it"| I["Internet"]
```

- **The engine** is one process in one container. That container needs all rights on the computer: Dagger's own start command and its chart for Kubernetes both ask for them.
- **A step** is a container that the engine starts with `crun`, a small program that many container systems use. The engine builds the description of the container itself. The program cannot be changed for another by a setting.
- **The network** is one bridge inside the engine. Every container gets an address on it. The engine also runs a small name server there.
- **A session** is one connection of a client, such as one call of the kernel of Loom. Files, secrets and ports of the client travel through it.

## What Dagger's sandbox is, in its own words

The owner doubted the first version of this note: would Dagger really build no isolation in? It does build it in, and the first version put the gaps before it. So this part comes first now.

Dagger's documents for version 0.21 have a page named "Sandboxed Runtime". It says: "Dagger is built to protect your host environment by default. All Dagger Functions are fully "sandboxed" and do not have direct access to the host system." And: "Dagger Functions cannot access host resources - such as the host environment, host services, host filesystem, or host SSH agent - unless you explicitly grant permission by passing them as arguments."

The same documents say what a step runs as: "with the `root` user, but without a full set of Linux capabilities and other standard container sandboxing provided by `runc`."

So the promise is about the host: the computer, its files and its secrets. Both halves were tried here, and both held. The documents make no promise about the outgoing network, about limits, or about two clients of one engine.

A second search was made for what the first could have missed.

- **The API was listed in full.** A container has about 100 functions. None is about the network, a limit or a sandbox.
- **The documents of the current version were searched.** The word "sandbox" stands in them twice, both times in the introduction. The page quoted above is not in them.
- **The web was searched** for a request to Dagger for such a setting, and for a document that names one. Neither was found. One search result pointed to another project that had come to the same answer, but its page could not be opened, so it is not counted here.

## What a container is

Seen from inside a container on a test engine:

| | A container as Dagger starts it | With the widest rights asked for |
| --- | --- | --- |
| Runs as | root | root |
| Rights (capabilities) | 14 of 41, the usual set of a container | all 41 |
| Filter on kernel calls (seccomp) | on | off |
| Own view of files, processes, network, names | yes | yes |
| Own set of accounts (user namespace) | no: root in the container is root on the computer | no |
| Can mount a file system, change a kernel setting, load a firewall rule | no | yes |
| Can make a device node | yes | yes |
| Sees devices such as `kvm`, `fuse`, the kernel log | no | yes |
| Limit on memory, processors, processes | none | none |

- **The fences are those of containerd and Docker.** Dagger takes the default description of a container from those libraries. So they can change when Dagger updates a library, with no word in Dagger's own notes.
- **Root is real root.** The engine uses no mapping of accounts. What keeps a step in is the short list of rights and the filter, not the account.
- **"No new privileges" is off.** A program in a container can gain rights through a file that is marked for it.
- **The widest rights are one flag away.** A call can ask for `insecureRootCapabilities`. A container then has every right of the engine, and the engine has every right on the computer. This is allowed by default.

## What a container can reach on the network

| | As Dagger starts it |
| --- | --- |
| The internet | yes |
| Names | yes, through the engine's name server, which asks the resolver of the computer |
| Other containers of the same engine, of any run | yes, by address |
| The engine | only its name server, of the ports that were tried |
| Servers of the computer | yes |
| Dagger's own API | yes, at an address inside the container, with a token that the container holds |

What the source shows:

- **There is no public setting for the network of one container.** Two settings exist inside Dagger, for no network and for the network of the engine itself. A client may not use them: the API refuses an argument that is marked as internal.
- **One road leads to them: a build file.** Dagger can build an image from a Dockerfile, and a line `RUN --network=none` or `RUN --network=host` in it sets the mode. Both were tried. With `none`, the command had no network at all. With `host`, the command ran on the network of the engine itself: it saw every interface of the engine and reached the internet.
- **The network of the engine can be shaped from outside.** The range of addresses and the name of the bridge are options of the engine. So is the whole network setup: the engine takes a setup file of the operator in place of its own. That was read and not tried.
- **The engine leaves a place for an operator's rules.** It creates a chain of firewall rules named `CNI-ADMIN` and puts it first, "so administrators can still override the accepts below". The earlier note used this chain and called it an inner part. That was too hard a word: it is there on purpose. No document names it.

## What Dagger gives that helps

| What | How it is turned on | Tried |
| --- | --- | --- |
| A proxy for all outgoing calls of the engine and its containers | `HTTP_PROXY` and `HTTPS_PROXY` on the engine. A container that sets its own value keeps it. | yes |
| A registry mirror for each registry | The file `engine.json` of the engine | yes |
| Certificate authorities in every container | Files in one folder of the engine. The engine installs them into each container before a command and removes them after. | yes |
| A switch that refuses the widest rights and the network of the engine | `security.insecureRootCapabilities: false` in `engine.json` | yes |
| A switch for the calls home | `DO_NOT_TRACK=1` on the engine | read, not tried |
| A switch for Dagger's own API in a container | An argument of the call that runs a command | yes |
| A choice of engine for each call | One variable of the client | yes, in every test |

The certificate authorities matter for the gateway. A gateway that opens an encrypted call needs every container to trust it. That looked like work in every image. Dagger does it for every container, for images in the style of Debian, Alpine, Red Hat and Nix.

## Where it falls short, and the way around

| Shortcoming | Why it matters for Loom | The way around | Tried |
| --- | --- | --- | --- |
| No fence for the network of one container | A step can send private code anywhere | Put the engine on a network with no way out, and give it one door | yes |
| A container reaches the servers of the computer | A step can call anything that listens there, such as a database of another project | A closed network on which the computer has no address. The door is then a container with two legs. | yes |
| The engine hands its proxy address to every container | A step that is given nothing acts in the engine's name | Give every step its own address. Or let the engine read from a registry mirror, so that it has no proxy address at all. | yes, both |
| A build file can ask for the network of the engine | It goes around a firewall rule inside the engine | The security switch refuses it. On a closed network it gains nothing anyway. | yes |
| The widest rights are one flag away | A step with them can leave its container | The same security switch | yes |
| A command can call Dagger's own API | A step can start containers, fetch pages and build images that Loom did not plan | Turn it off for every command that a model chose | yes |
| No limit on memory or processes | One step can starve the computer | Limit the engine as a whole. A step that ate memory was stopped, and the engine went on. | yes |
| Two runs share the network | A step of one run can call a step of another | One engine for each run | read, not tried |
| A cache volume is shared by name | One run can read, and spoil, what another wrote | One engine for each run. Or names for cache volumes that only Loom chooses. | the sharing was seen |
| Root in a step is root on the computer | A way out of the container is a way to everything | Run the engine in a container of an ordinary account | yes |
| All steps share one kernel | A flaw in the kernel is a way out | A small virtual machine around the engine | no |

### The setup that was tried

One setup holds most of these ways around together. It was run, and a build worked in it.

- **A network with no way out, on which the computer has no address.** A container on it reached no server of the computer, at any of three addresses.
- **A door with two legs.** The door of the earlier experiment, as a container with one leg on that network and one on the ordinary network.
- **An engine with two settings:** the security switch, and no calls home.
- **Each step with its own address at the door,** and with Dagger's own API turned off.

A step installed a package through the door, in its own name. The journal of the door held two callers and nothing else.

Three more were tried one by one.

- **A registry mirror in place of the proxy address.** The engine pulled its image through a mirror on the closed network. A container then held no proxy address of the engine at all. This only covers one registry for each mirror.
- **A limit on the engine.** The engine was given 1 GB. A step that ate memory was stopped by the kernel, and the next step ran. Dagger takes care that the kernel stops a step before the engine.
- **The engine in a container of an ordinary account.** The engine was started with Podman, by an account that is not root. It pulled an image and ran a step. Root in that step was the ordinary account on the computer, and the step could no longer make a device node. Only one plain step was tried this way.

## Dagger's own API, from inside a container

In this version every command gets a token for Dagger's own API unless the call turns it off. The source says: "Nesting is opt-out in the v1.0 API." A module needs it, because that is how the code of a module calls Dagger.

What a command can do with it was tried:

| The command asked for | Result |
| --- | --- |
| A folder of the computer that started the work | Not given. It got the files of its own container. |
| A variable of the dagger command | Not given |
| A port that only that computer can reach | Not reached |
| A page on the internet | Fetched by the engine |
| A new container | Given |

So the token is no way to the files or the secrets of the computer. For a command in a container, "the computer" is its own container. It is a way to more work: containers, fetches and builds that the workflow did not plan. A build from a build file was tried from the dagger command, and not from inside a container. On a closed network those fetches end at the door, in the engine's name.

One flag gives a command a whole new session in place of a nested one. The source says that every request to it "is a root client". It was not looked into further.

## Between two runs on one engine

- **The network:** a container of one run found a container of another run by trying addresses, and read what it served.
- **Cache volumes:** a run wrote a note into a cache volume, and the next run read it. A cache volume is known by its name, with no part for the run. For the code of a module, Dagger adds the module to the name, so two modules do not share one by accident.
- **Secrets:** the source says that a result which was made with a secret is only given to a session that holds that secret itself. This was read and not tried.
- **Results:** one reader of the source suspects that a client could ask for the result of another session by its number. This is a lead and nothing more. Nobody checked it.

For one person, all runs are that person's own, so this is a question of order more than of safety. For a team it is the reason why each run gets an engine of its own.

## What this means for Loom

This part is the view of this note. Nothing in it is decided.

- **Loom has to start and shape its own engine.** Every way around works on the engine from outside. The engine that the dagger command starts by itself has none of them.
- **The setup above could be the engine of milestone 5:** a closed network, a door, the security switch, no calls home, an address for each step, a limit on the engine, and Dagger's own API off for commands that a model chose.
- **The kernel of Loom and the door do not have to be one program on the computer.** If the computer has no address on the closed network, the door is a container with two legs. The design says today that the gateway is a part of the kernel. Both can hold if the kernel runs the door as its own small container, but this is new and it needs a decision.
- **The security switch needs a check first.** It refuses the widest rights for every call. If a module of Loom needs them, it stops working. This was not checked against the modules of Loom.
- **The certificate authorities open a door for the gateway.** The gateway could open an encrypted call, add a credential and keep a capture, for a client that cannot be pointed at another address. The design lists this as not designed.
- **A command with no network is possible, through a build file.** It is a side road and not a setting. It should not carry a design.
- **For a team, one engine for each run is still right,** and the real fence is a small virtual machine around that engine. The engine in a container of an ordinary account is a cheap step in that direction, and it works today.

## What is still open

- Whether the modules of Loom work with the security switch on.
- Whether a module of Loom works on the engine in a container of an ordinary account, and on a closed network there.
- Whether a model call works on a closed engine. This needs a run that calls a model.
- Whether the kernel of Loom should run the door as a container, or keep an address on the closed network and guard the computer with a rule.
- How a mirror serves more than one registry. A module of Loom pulled from two registries and one package index.
- Whether a client can reach the result of another session by its number.
- What a new session inside a container may do.
- Whether the engine works inside a small virtual machine. The earlier research gave a two day test for it.
- The fences come from two libraries. A check of them belongs to every update of Dagger.

## How this was made

- Dagger's source was read at the tag `v1.0.0-beta.28`, commit `856a3da`, which is the version of the installed command.
- Two research agents read the source, one for the network and one for isolation, and gave a file and a line for each claim. Nothing in this note rests on Dagger's website: several of its pages could not be opened.
- These claims were then checked by hand against the lines: the two hidden network settings, the default for Dagger's own API, the security switch and its default, the proxy variables, the name of a cache volume, the options for the network of the engine, the firewall chain, the calls home, no mapping of accounts, and the new session.
- Given as the agents reported them, and not checked by hand: the exact list of rights and fences from containerd, the handling of secrets, the certificate authorities in the source, the number of a result, and what Dagger's own model tools may call.
- The experiments were run on 2026-12-21 on one Linux computer, with Docker 29.10.1 and Podman 6.2.0. They started engines of their own and removed them. The engine that other work uses was not touched. No model was called. The code and the full output are in [research/experiments/dagger-isolation](https://github.com/emil-jacero/loom-design/tree/main/research/experiments/dagger-isolation).
- After the owner's doubt, the API and Dagger's documents were searched a second time for a setting on the network, on limits or on a sandbox. None was found. The words of Dagger on its sandbox are quoted from the documents of version 0.21 in the same source tree.
- An earlier reading of the source, from 2026-11-19, looked at running the engine in a small virtual machine. It is in the workspace of Loom and in no public repo.
