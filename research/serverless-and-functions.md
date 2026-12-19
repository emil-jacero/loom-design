# Serverless and functions as a service

This is a research note, not a design. It asks one question for the [Platform service](../docs/platform-service.md):

> Is there an existing system that can run the small pieces of code that a workflow wrote, so that Loom does not have to build that part itself?

The small pieces of code are the check of a trigger ("ask this feed what is new") and the fetch of a live data source ("call this API and pick four fields"). The note [WebAssembly for what a workflow wrote](webassembly-for-workflow-code.md) looked at running them inside the Platform service. This note looks at systems that are built to run such code.

## The words

- **A function** is a small piece of code with one job. It runs when something starts it, and then it ends.
- **Functions as a service**, FaaS for short, is a system that keeps many functions, starts each one when its event comes, and stops it after.
- **Serverless** is the wider word for the same idea: the person who writes the function does not run a server for it.
- **A cold start** is the time a function takes to answer when no copy of it is running yet.

## What Loom asks of such a system

1. **One computer.** It runs on one computer with no Kubernetes, because Loom starts with one person.
2. **Two ways to start a function.** A timer, for the check of a trigger, and a call over HTTP, for the fetch of a live data source.
3. **One way out.** The operator controls every outside call of a function, and the credential is added outside the function. The function holds none.
4. **New functions while it runs.** A workflow writes a new function, and the system takes it in with no restart.
5. **Free to use, and alive.** An open licence, and a release in the last year.

## The short answer

No system that was read meets all five. Three come close, and each leaves a part that Loom would build. wasmCloud does not handle all of it today, but its plans point the same way as Loom.

| System | One computer | Timer and HTTP | One way out | New functions while it runs | Free and alive |
| --- | --- | --- | --- | --- | --- |
| Spin | Yes | HTTP yes. The timer is an experimental plugin. | A list of allowed hosts, yes. Adding a credential only by building your own Spin in Rust. | Not found | Yes |
| workerd | Yes | HTTP yes. Timer not settled. | Every outside call can go to one service of the operator. | Not settled | Yes, but it says it is not a hardened sandbox |
| wasmCloud | For development, yes. Its main path is Kubernetes. | HTTP yes. No timer was found. | A list of allowed hosts, yes. Adding a credential is a proposal, not built. | Not settled | Yes |
| OpenFaaS and faasd | faasd yes | Yes | Not read | Yes | No: the free edition is for hobby use only |
| Knative, Fission | No, they need Kubernetes | | | | Yes |
| Nuclio, OpenWhisk, Fn | Yes, with Docker | Not read | Not read | Not read | OpenWhisk and Fn look quiet |

## How the note was made

Two research runs read the sources on 2026-12-19. The facts that the answer rests on were opened a second time and are marked **checked**. A fact marked **read once** comes from a research run alone. A fact marked **not settled** has no source yet.

## Systems built on WebAssembly

### Spin

Spin is "an open source framework for building and running fast, secure, and composable cloud microservices with WebAssembly" ([README](https://github.com/spinframework/spin), read once). It runs components on the runtime Wasmtime, which is written in Rust. It is in the CNCF since 2025-01-21, at the first level, and its latest release is 4.4.0 of 2026-12-16 ([CNCF](https://www.cncf.io/projects/spin/), [releases](https://github.com/spinframework/spin/releases), read once). The company behind it, Fermyon, was bought by Akamai, announced on 2025-12-01 ([Akamai](https://www.akamai.com/newsroom/press-release/akamai-announces-acquisition-of-function-as-a-service-company-fermyon), read once).

- **One computer: yes.** "You can run the Spin CLI on a server just as you do on your development workstation", with the warning that "the command line provides no recovery or failover features" ([deploying](https://github.com/spinframework/spin-docs/blob/main/content/v4/deploying.md), read once).
- **Timer and HTTP: partly.** HTTP is built in. For a timer, "Spin has experimental support for creating and running components on a schedule", as a plugin that is installed apart ([triggers](https://github.com/spinframework/spin-docs/blob/main/content/v4/triggers.md), checked).
- **A list of allowed hosts: yes.** "By default, Spin components are not allowed to make outgoing HTTP requests", and with a list "the Wasm module can make HTTP requests only to the specified hosts" ([outbound HTTP](https://github.com/spinframework/spin-docs/blob/main/content/v4/http-outbound.md), checked).
- **Adding a credential: not with Spin as it comes.** The same page describes no way for the operator to add a header (checked). A secret reaches a component as a variable, so the component holds it ([variables](https://github.com/spinframework/spin-docs/blob/main/content/v4/variables.md), read once). That is the opposite of what Loom asks.
- **Adding a credential: yes, in your own build.** The code of Spin has a hook, `OutboundHttpInterceptor`, that gets each outgoing request and may change it, answer it or stop it ([intercept.rs](https://github.com/spinframework/spin/blob/main/crates/factor-outbound-http/src/intercept.rs), checked). It is for a program written in Rust that builds its own runtime from the parts of Spin. Spin calls such custom work "an experimental feature" ([extending and embedding](https://github.com/spinframework/spin-docs/blob/main/content/v4/extending-and-embedding.md), read once).
- **New functions while it runs: not found.** The settings are fixed when the application starts. `spin watch` restarts the application on a change ([running apps](https://github.com/spinframework/spin-docs/blob/main/content/v4/running-apps.md), read once). **Not settled.**
- **Cold start:** the project says "millisecond cold start times" and gives no number ([index](https://github.com/spinframework/spin-docs/blob/main/content/v4/index.md), read once).
- **Languages:** Rust, Go, JavaScript and Python have kits from the Spin team (README, read once).

### workerd

workerd is "the open-source JavaScript and WebAssembly runtime behind Cloudflare Workers", under the Apache 2.0 licence. It can be used "to self-host Workers and Durable Objects" ([README](https://github.com/cloudflare/workerd), checked). It has a release almost every day (read once).

- **One way out: yes, by design.** A worker has a setting `globalOutbound` that names the service which gets every outside call of the worker. The default is the internet, and the operator can name another service ([workerd.capnp](https://github.com/cloudflare/workerd/blob/main/src/workerd/server/workerd.capnp), read once). That service can be the operator's own, so it could add a credential. No page that was read says so in words: **not settled**.
- **It is not a sandbox for hostile code.** "workerd is not a hardened sandbox", and "run possibly-malicious code inside a virtual machine or another secure sandbox" (README, checked).
- **Languages:** JavaScript and WebAssembly. Python is experimental (README, read once).
- **Timer, and new workers while it runs: not settled.**

### wasmCloud

wasmCloud is "a cloud native platform for running WebAssembly workloads across any cloud, Kubernetes, datacenter, or edge". It is in the CNCF at the second level, Incubating, under the Apache 2.0 licence, and it ships a release every two weeks ([README](https://github.com/wasmCloud/wasmCloud), checked). Its latest release is 2.14.0 of 16 December 2026 ([releases](https://github.com/wasmCloud/wasmCloud/releases), read once).

wasmCloud was rebuilt in 2026. Version 2 came in March 2026 ([launch post](https://wasmcloud.com/blog/wasmcloud-v2-is-here/), read once). Much that is written about wasmCloud describes version 1, with its "lattice" and "capability providers", and no longer holds. This note is about version 2.

- **What it is made of.** Its core is `wash-runtime`, "the embeddable Rust runtime that powers `wash dev`, the cluster host, and custom embedded hosts". It "wraps Wasmtime with a plugin-based capability model" (README, checked). It runs components, on Wasmtime 48 with WASI 0.3 ([runtime docs](https://wasmcloud.com/docs/runtime/), checked).
- **One computer: for development.** `wash dev` is a "hot-reload development loop with an embedded host". The host for real use, `wash host`, is "a cluster host" that is reached "over NATS", which is a message system that then runs beside it (README, checked). The maintainers say their time "is focused on the most common deployment path, which is Kubernetes" ([post on the new runtime](https://wasmcloud.com/blog/2025-11-05-introducing-the-next-generation-wasmcloud-runtime/), read once). Whether one computer with no Kubernetes is a supported way to run it for real is **not settled**.
- **Timer and HTTP: HTTP only.** A component is started by an incoming HTTP call (runtime docs, checked). No timer was found. The docs show a long-running "service" that calls a component in a loop ([services guide](https://wasmcloud.com/docs/wash/developer-guide/create-services/), read once).
- **A list of allowed hosts: yes.** "If `allowedHosts` is empty or the field is omitted, all outbound HTTP requests are denied". One trap: `wash dev` allows every host when the project names none, so a component can work in development and fail later ([troubleshooting](https://wasmcloud.com/docs/troubleshooting/), checked).
- **Adding a credential: proposed, not built.** A proposal of 2026-11-18 describes exactly what Loom asks: "You can't leak what you don't have." The component reads only a placeholder, and "the host substitutes only the secret, and refuses the request anywhere else". The proposal is open, and its changes are drafts ([issue 6007](https://github.com/wasmCloud/wasmCloud/issues/6007), checked).
- **Inside another program: in Rust only.** The runtime "is a Rust crate" (runtime docs, checked). No way to hold it inside a Go program was found.
- **Limits on one component:** the docs give limits for the whole host, and none for one component's time or memory ([crate README](https://github.com/wasmCloud/wasmCloud/tree/main/crates/wash-runtime/README.md), read once). **Not settled.**
- **New components while it runs, driven from a Go program: not settled.**

### Can an Extism plugin run on wasmCloud?

No source from either project answers this. The facts point to no.

- wasmCloud runs **components**: the newer kind of module, which states its interfaces in the standard way.
- An Extism plugin is a **plain module** that asks its host for Extism's own functions. Only an Extism host offers those.
- The makers of Extism have ruled components out for now: "We don't intend to support component model right now", and "it's definitely not happening now or soon" ([issue 666](https://github.com/extism/extism/issues/666), statements of 2024, checked).

So Extism and wasmCloud are two answers to the same question, and a design picks one. Extism is the small one: a library inside your own program, in Go or Rust, with its own interface. wasmCloud is the large one: a platform of its own, in Rust, with the standard interface. This is the same fork as in the first note, the own way against the standard way.

### Others, in short

- **Wasmer Edge** is a hosted service. Whether it can be run on one's own computer is **not settled**.
- **WasmEdge** is a runtime. Whether it has a system for functions is **not settled**.
- **Fastly Compute** runs on Fastly. Its tool Viceroy "provides local testing for developers" ([README](https://github.com/fastly/Viceroy), read once).
- **runwasi** lets containerd run WebAssembly. It has no timers and no HTTP routes of its own (read once).

## Systems built on containers

These run a function as a container, so a function can be written in Go, in Rust or in anything else.

- **OpenFaaS** needs Kubernetes. **faasd** is its version for one computer. The free edition "is licensed for individual exploration and hobbyist use", and "internal use within a company or business requires a license" ([README](https://github.com/openfaas/faas), checked). This rules it out for anything beyond a hobby.
- **Knative** "builds on Kubernetes" ([README](https://github.com/knative/serving), read once).
- **Fission** is "Kubernetes-native". Its README gives a cold start of "about 100msec" with warm containers ([README](https://github.com/fission/fission), read once).
- **Nuclio** can run "as a standalone Docker container", with each function in its own container. Its latest release is 1.18.0 of 2026-11-26 ([README](https://github.com/nuclio/nuclio), read once).
- **Apache OpenWhisk** can run as one program with its functions in Docker containers. Its latest release is 2.0.0 of 2024-04-07 ([README](https://github.com/apache/openwhisk), read once).
- **Fn Project** runs on one server. Its latest release on GitHub is from 2017 (read once).

For Loom these add little. Loom already has a system that runs code in containers, which is Dagger. None of the pages that were read describes a way to add a credential to the outside calls of a function.

## Without a system

- **The Go `plugin` package** loads Go code into the same program. It is no sandbox: the code shares the memory of the program ([Go docs](https://pkg.go.dev/plugin), read once).
- **go-plugin of HashiCorp** runs a plugin as its own process and talks to it over RPC. A crash of the plugin does not crash the host. It does not limit what the process may reach ([README](https://github.com/hashicorp/go-plugin), read once).
- **Sandboxes of the operating system**, such as bubblewrap, Landlock, seccomp and gVisor, limit files, ports and system calls. None of them can read or change an HTTP request, so none can add a credential ([Landlock](https://docs.kernel.org/userspace-api/landlock.html), read once).
- **A WebAssembly runtime inside the Platform service.** This is what the note [WebAssembly for what a workflow wrote](webassembly-for-workflow-code.md) measured.

## What this means

These are the conclusions of the note. They are not decisions.

- **The hard need is the third one.** Many systems can keep a list of allowed hosts. Almost none can add the credential outside the function, because they were built for code that its owner trusts. Loom runs code that no person wrote.
- **Spin as it comes does not fit.** It hands the secret to the component, and the timer is an experimental plugin.
- **Spin as a set of parts could fit.** A program in Rust can build its own runtime from Spin and step into every outside call. That is the standard way of the first note, with much of the work done. It means Rust.
- **workerd has the right shape for the way out, and the wrong promise for safety.** It says itself that it is no sandbox for hostile code.
- **wasmCloud does not handle all of it today.** It has no timer, its way to add a credential is a proposal, its main path is Kubernetes, and it can be held inside a Rust program only. But its proposal for credentials is the closest match to what Loom asks that was found anywhere. It is worth reading again in some months.
- **The two WebAssembly systems that come closest are built on Wasmtime, in Rust.** Spin, wasmCloud and the standard way of the first note all lead there. Go with wazero leads to a part that Loom builds itself, which the experiment showed to be small and fast.
- **The container systems solve a problem Loom does not have.**

## Not settled

- Whether Spin can take in a new component while it runs.
- Whether wasmCloud runs for real on one computer with no Kubernetes, and what must run beside it.
- Whether wasmCloud can take in a new component while it runs, on the word of a Go program.
- Limits on the time and memory of one component in wasmCloud.
- Whether workerd can start a worker on a timer, and take in a new worker while it runs.
- A measured cold start for Spin and for workerd.
- How the outside calls of a function are controlled in OpenFaaS, Knative, Fission, Nuclio and OpenWhisk.
- Whether Wasmer Edge and Fastly Compute can be run on one's own computer.
