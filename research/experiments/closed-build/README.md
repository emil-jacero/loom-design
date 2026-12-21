# PROTOTYPE: a build on a Dagger engine with no way out

Throwaway code that answers one question for the design of Loom. It is evidence, not product code. Written and run on 2026-12-21, with Dagger v1.0.0-beta.28, Docker 29.10.1 and Go 1.27.5. It calls no model.

## Question

The [experiment before this one](../closed-network/) found that a Dagger engine on a network with no way out closes everything. Its price was that the engine could not pull an image or fetch a package any more.

Can a build work on such an engine, when images and packages come through one door?

## Setup

- **A network with no way out:** a Docker network made with `--internal`. This computer has one address on it.
- **The door:** `door/main.go`, about 170 lines of Go with no library. It listens on that one address. It is a forward proxy: a caller asks it for a host, and it passes the call on when the host is on the caller's list. A caller is known by a token, which it sends as the user name of the proxy. An encrypted call stays encrypted from end to end, so the door sees the host and the size, and not the content.
- **The callers:** `callers.json` names two. The engine may reach the hosts that images and the Python SDK of Dagger come from. One step may reach the package servers of Alpine and of Python.
- **The engine:** a Dagger engine of its own on that network. It is told one thing, through the variables `HTTP_PROXY` and `HTTPS_PROXY`: the address of the door, with the engine's token.
- **The steps:** small scripts in `steps/`, run in containers. A step gets its own address at the door through the same variables, set on its container.
- **The module:** a copy of one real module of Loom, `modules/snapshot` of loom-engine, called with the same command that the kernel of Loom uses. The copy is made in `work/` and loom-engine is not changed.

`run.sh` starts everything, runs the parts, and removes everything at the end. The engine that other work uses is not touched.

## Run

```
sh run.sh
```

It needs docker, go, python3, git and the dagger CLI. Part C needs a clone of loom-engine in the folder beside loom-design, or `LOOM_ENGINE` set to its folder. A run takes about one minute and downloads about 200 MB.

The dagger commands run in two small git repos under `work/`, so the file `dagger.lock` that dagger writes lands there and not at the root of this repo.

While it runs, a second small web server listens on all addresses of this computer, on port 18093. It serves one file with the word "hello". It stands for any other server of the computer.

## Outcome

Full output: `outcome.txt`.

| What was tried | Result |
| --- | --- |
| The engine pulls an image | Worked, through the door |
| A container asks for a name or an address on the internet | No answer. Not even a name resolves. |
| A step installs a system package and a Python package | Worked, through the door, in the name of the step |
| A step asks for a host that it was not granted | Refused by the door |
| A module of Loom is called as the kernel calls it | Worked. The first call took 8 to 14 seconds in three runs. On an open engine it took 13 to 16. |
| A step asks the door with no token | Refused |

So the answer is yes. The door wrote every call with the caller, the host and the size. A build needed nothing but two variables on the engine and two on the step.

What the run also found:

- **The engine gives its own address at the door to every container.** A container that is given nothing holds the engine's token, and reaches every host that the engine may reach. This is how Dagger's proxy setting works: it passes the variables "from the engine to all containers" ([pull request 7255 of Dagger](https://github.com/dagger/dagger/pull/7255)). A step that got its own address did not hold the engine's token.
- **The build of a module runs in the engine's name.** The packages that the Python SDK installed for the module are in the journal as calls of the engine. The door cannot tell the engine from a module that is being built.
- **Dagger's own API is still a way around, but a narrow one.** A step asked the engine to fetch a page. For a host that nobody granted, the door refused the engine. For a host that the engine was granted, the engine fetched the page for the step. With `--disable-dagger-in-dagger` on the command, the step could not ask.
- **Other servers of this computer can be reached.** A container reached a server of this computer that listens on all addresses. The network with no way out keeps a container from the internet. It does not keep it from the computer that it runs on.
- **The engine tries to call home.** It asked for `api.dagger.cloud` once. The door refused, and everything worked.
- **A dagger script in the workspace of Loom asks for more.** A plain `dagger -c` script that ran in the copied workspace wanted `github.com`, for the SDK module that the workspace names. The module call did not. The steps of this run use an empty workspace.
- **One client asked for an encrypted address in the open.** The `wget` of BusyBox hands the whole address to the proxy and lets the proxy make the encrypted call. The door then sees the path and the content of that call. Other clients, such as `apk` and `pip`, opened a tunnel.

## Not tested

- A model call on the closed engine.
- A step that must reach an outside system with a credential. That is the other form of the door, in [outside-door](../outside-door/).
- A registry mirror at the door in place of the proxy variables, so that the engine has no token that a container could hold.
- A rule on this computer that lets a container reach the door and no other server.
- Go, Node and Rust packages, and a large build.
- What the door should keep of what was read. This door keeps the host and the size only.
- Whether a second run with a warm cache needs the door at all.
