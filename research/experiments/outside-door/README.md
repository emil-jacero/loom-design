# PROTOTYPE: the outside door, with a git connector as a WebAssembly module

Throwaway code that answers one question for the design of Loom. It is evidence, not product code. Written and run on 2026-12-21.

## Question

Can a tool stay one part, with its ordinary client, when every outside call has to pass a door that knows the launch, names the act, checks a grant, adds the credential and records the call? And can the part that names the act be a WebAssembly module?

## Setup

- `forge/`: a fake git forge. Bare repos served by git's own HTTP backend, behind one credential. It counts calls that come without it.
- `connector/`: the connector for git, in Go, built as a WASI 0.1 reactor (`GOOS=wasip1`). It has one export, `judge`. It gets the method, the path, the query and the first 64 KB of the body of a call, and answers with the act, the repo and the refs. It makes no call.
- `door/`: the stand-in for the kernel, in Go with wazero 1.12.0. A tool calls `http://door/launch/<token>/<connection>/<path at the outside system>`. The door finds the launch by the token, starts a fresh instance of the connector for the call, checks the grant, removes any credential that came, adds the real one, passes the call on and writes one line to a journal.
- `run.sh`: the step as a plain process. `run-dagger.sh 18080:18080` with `step.sh`: the step inside a Dagger container (`alpine/git`, dagger v1.0.0-beta.28), which reaches the door through a host service.
- Two launches: A may read and push the repo `demo`. B may only read it.

## Run

```
sh run.sh
sh run-dagger.sh 18080:18080
```

The first needs Go 1.24 or later, git and curl. The second also needs Dagger. Both use the ports 18080 and 18081 of this computer.

A Dagger command can leave a file `dagger.lock` at the root of the repo that it runs in. Delete it after the run.

## Outcome

Full output: `outcome.txt` and `outcome-dagger.txt`. What it means for Loom is in the research note [Identity](../../identity.md).

- Plain `git clone`, `git commit` and `git push` worked through the door, from a process and from a Dagger container. The tool is one part.
- The step held no credential and no placeholder. Git sends a credential only when it is asked, and the door never asks. What the step holds is its address at the door, with the token of the launch in it.
- The connector told four acts apart: read, push of a branch, removal of a ref, push of another ref such as a tag. For the last three it read the commands at the start of the body of the push.
- Five things were refused, and none of them reached the forge: a push by B, the removal of a branch by A, a tag by A, another repo by A, and an unknown token.
- Each call is a line in the journal: the launch, for whom, the connection, the act, the repo, the refs, the status. The credential is in no folder of a step, not in the journal and not in Dagger's output.
- Time: the connector took a median of 4.4 ms a call, with a fresh instance each time (a module of 4.4 MB from the Go toolchain; it compiles once in about 1 s). A whole call through the door took a median of 7.5 ms. A clone took 42 ms through the door and 25 ms straight.
- Around the door: the forge refused a call with the placeholder. From the Dagger container the forge on this computer could not be reached at all, but a page on the internet answered. So the network of a Dagger container is open unless something closes it.
- Seen by the way: a Dagger container holds variables named `DAGGER_SESSION_TOKEN` and `DAGGER_SESSION_PORT`. What a step could do with them was not looked into.

## Not tested

- HTTPS, and a real forge.
- A large push: the door reads the whole body into memory.
- A client that cannot be pointed at another address.
- Git over SSH. It cannot pass this door.
- A grant for single branches. The grant names acts and repos only.
- A model that calls the tool.
- The token in the address: it lands in `.git/config` of the clone, and it is a credential for the door as long as the launch lives.
