# WebAssembly for what a workflow wrote

This is a research note, not a design. It asks one question for the [Platform service](../docs/platform-service.md):

> Can a small piece of code that an agent wrote run safely and fast as a WebAssembly module inside the Platform service, with exactly one way out that the Platform service controls?

**One way out** means this. The code may call the outside, such as a feed or an API, through one single function, and that function belongs to the Platform service. Every outside call passes through it, so the Platform service can check the address, add the credential, or refuse the call. The code has no other path: not to the network, not to files, and not to the computer it runs on.

The code in question is the check of a trigger ("ask this feed what is new") and the fetch of a live data source ("call this API and pick four fields"). No person wrote it, so it must not be able to reach anything it was not given, and it must hold no credential.

## The short answer

Yes for all three, for a module written in Rust or Go. Not known yet for a module written in JavaScript or Python.

- **Safely:** a module can reach nothing but what its host hands it. This holds for every runtime that was read.
- **One way out:** the single function for outside calls can be built in two ways, and they do not mix. The choice between them is also the choice between Go and Rust.
- **Fast:** no project publishes a start time, so it was measured. A compiled module started and made its fetch in 1 to 7 ms. See [What was measured](#what-was-measured).

## How the note was made

A research run read the sources on 2026-12-19. The facts that the answer rests on were then opened a second time and are marked **checked** below. A fact marked **read once** comes from the research run alone. A fact marked **not settled** has no source yet.

## What a module can reach

A module runs in a sandbox, and it "can't escape the sandbox without going through appropriate APIs" ([WebAssembly security](https://webassembly.org/docs/security/), read once). In Wasmtime, "all interaction with the outside world is done through imports and exports", and there is "no raw access to system calls or other forms of I/O" ([Wasmtime security](https://docs.wasmtime.dev/security.html), read once).

An import is a function that the host hands to the module. So a module that gets one import for outside calls, and no other, has one way out. This follows from the two statements above. No source says it in these words.

The sandbox protects the host from the module. It does not protect the module from itself: a bug inside a module can still overwrite the module's own memory (same page, read once).

## Two ways to build the one way out

### The standard way: a component and `wasi:http`

WASI is the set of standard interfaces between a module and its host. Since WASI 0.2 a module can be a **component**, which states the interfaces it needs, and one of them is `wasi:http` for outgoing calls.

- **The standard is moving fast.** WASI 0.2 was launched on 2024-01-25 ([Bytecode Alliance](https://bytecodealliance.org/articles/WASI-0.2), read once). WASI 0.3.0 shipped on 2026-06-11 and 0.3.1 on 2026-08-11, and Wasmtime 46 and later enables 0.3 by default ([WASI roadmap](https://wasi.dev/roadmap), checked).
- **The host can step in, in Rust.** The crate `wasmtime-wasi-http` has a trait `WasiHttpHooks`, "a trait which provides hooks into internal WASI HTTP operations". Its method `send_request` gets the request of the module by value and returns the response or an error ([WasiHttpHooks](https://docs.rs/wasmtime-wasi-http/latest/wasmtime_wasi_http/trait.WasiHttpHooks.html), version 51.0.2, checked). So a host written in Rust can change a request, add a credential to it, or refuse it. The page gives the signature and does not say this in words, so it is an inference from the signature.
- **Go has no good way in.** See the runtimes below.

### The own way: one function of the host

The host defines one function, for example "call out", and hands it to the module. The module passes the address, the method and the body. The host checks the address, adds the credential, makes the call through the gateway and returns the answer.

- This works in every runtime, in Go too.
- It is no standard. A module written for Loom runs only in Loom, and Loom owns the small library that a module uses to call the function.

## The runtimes

| | wazero | Wasmtime from Go | Wasmtime from Rust |
| --- | --- | --- | --- |
| Language of the host | Go | Go | Rust |
| Needs cgo | No | Yes | Does not apply |
| Components | No, and not planned | Files for it exist. How much they cover is not settled. | Yes |
| `wasi:http` | No, and not planned | Not settled | Yes, with hooks for the host |
| Cap on time | The call ends when its Go context ends | Not settled | Fuel, or epoch interruption |
| Cap on memory | A limit in pages for each module | Not settled | `StoreLimits` |

**wazero** is written in pure Go: "it has zero dependencies, and doesn't rely on CGO" ([README](https://github.com/tetratelabs/wazero/blob/main/README.md), read once).

- **No components and no `wasi:http`.** Both requests are closed as not planned. On components a maintainer wrote: "sorry the answer is definitely no until it is standardized in the w3c recommendation", and he did not expect that "in at least for the next 5 years or so" ([issue 2200](https://github.com/tetratelabs/wazero/issues/2200), checked). On `wasi:http`: "definitely no until it becomes the w3c recommendation" ([issue 2350](https://github.com/tetratelabs/wazero/issues/2350), checked).
- **Functions of the host** are ordinary Go functions ([wazero docs](https://wazero.io/docs/), read once).
- **Caps:** `WithMemoryLimitPages` for memory, and `WithCloseOnContextDone` for time, which "is especially useful when one wants to run untrusted Wasm binaries" ([Go package docs](https://pkg.go.dev/github.com/tetratelabs/wazero), version 1.12.0, read once).
- **A compiled module can be cached**, in memory or in a folder (same page, read once).
- **A known limit:** wazero does not resolve symbolic links safely, so a module that is given a folder can get out of it. The maintainers call it a documented limit and plan no fix ([issue 2586](https://github.com/tetratelabs/wazero/issues/2586), read once). It does not matter for a module that is given no folder.

**Wasmtime from Go** (`wasmtime-go`) "uses CGO to consume the C API of the Wasmtime project", and its ready-made builds cover only x86_64 on Linux, macOS and Windows ([README](https://github.com/bytecodealliance/wasmtime-go), version 51.0.1, checked). The repo holds files for the component model, and its README says nothing of them or of `wasi:http`. What they cover is **not settled**.

**Wasmtime from Rust** is where the standard way lives. Time is capped with fuel, which is exact, or with epoch interruption, which "has been measured at around a 10% slowdown" ([interrupting Wasm](https://docs.wasmtime.dev/examples-interrupting-wasm.html), read once).

- **A security note:** one advisory of 2026 allowed a module to reach memory outside its sandbox (CVE-2026-34987, [advisory](https://github.com/bytecodealliance/wasmtime/security/advisories/GHSA-xx5w-cvp6-jv83), read once). It needs the Winch compiler, which is not the default. The full list of advisories was not read: **not settled**.

## Extism, a ready-made layer for plugins

The note [Extism in depth](extism.md) goes further, with an experiment.

[Extism](https://github.com/extism/extism) is a framework for exactly this shape: a host program that runs small plugins. It says it offers "secure & host-controlled HTTP without WASI, runtime limiters & timers" (README, checked). It takes the own way: its plugins call a function of the host named `http_request`.

- **In Go it runs on wazero** ([Go SDK](https://github.com/extism/go-sdk), checked). **In Rust it runs on Wasmtime**, version 50.0.4, with the older WASI 0.1 only ([Cargo.toml](https://github.com/extism/extism/blob/main/runtime/Cargo.toml), checked).
- **It refuses a call to a host that is not listed.** The Go code starts from "not allowed", accepts an exact name or a pattern from `AllowedHosts`, and otherwise stops the call with "HTTP request to ... is not allowed" ([host.go](https://github.com/extism/go-sdk/blob/main/host.go), checked). In the manifest, an empty list allows no host, and the value `null` allows every host ([manifest](https://extism.org/docs/concepts/manifest/), checked). That second case is easy to get wrong.
- **It cannot add a credential.** The same code sets only the headers that the plugin itself sent, and it sends the call with Go's default client. There is no hook for the host (checked). So Extism's own HTTP function does not meet the need "the module holds no credential, the host adds it". The host would hand the plugin its own function for outside calls, which Extism allows, and leave `AllowedHosts` empty.
- **Caps:** memory in pages, the size of an HTTP answer, and a timeout ([manifest](https://extism.org/docs/concepts/manifest/), checked for memory; the timeout is read once).
- **Languages for a plugin:** Rust, JavaScript, Python, Go, C, Zig and more (README, read once).
- **No components.** A plugin is a plain module, and the makers of Extism have ruled the component model out for now ([issue 666](https://github.com/extism/extism/issues/666), checked). So a plugin is not likely to run on a system built for components, such as wasmCloud. No source from either project says so in words.

## Other tools

- **Spin** is a framework for serverless applications in WebAssembly, in the CNCF since 2025-01-21 ([CNCF](https://www.cncf.io/projects/spin/), read once). Its manifest has `allowed_outbound_hosts`, and with no list "no outbound access is permitted" ([manifest reference](https://spinframework.dev/v3/manifest-reference), read once). It is a server of its own with its own triggers. Whether another program can hold it inside itself is **not settled**.
- **wasmCloud** is a platform of its own for WebAssembly, built on Wasmtime in Rust. The note [Serverless and functions as a service](serverless-and-functions.md) reads it in depth, and answers whether an Extism plugin can run on it.

## The languages a module can be written in

All rows are read once, from [wasi.dev](https://wasi.dev/languages) and the pages named.

| Language | Component (the standard way) | Plain module (the own way) | Note |
| --- | --- | --- | --- |
| Rust | Yes, target `wasm32-wasip2`, since Rust 1.82 | Yes | The best supported. |
| Go | Not with the Go toolchain ([issue 65333](https://github.com/golang/go/issues/65333) is open). TinyGo can. | Yes, `GOOS=wasip1` | |
| JavaScript | Yes, with ComponentizeJS, which calls itself "an experimental project". The engine inside is about 8 MB. | Yes, with Javy (from 869 KB) or the Extism kit | [ComponentizeJS](https://github.com/bytecodealliance/ComponentizeJS), [Javy](https://github.com/bytecodealliance/javy) |
| Python | Yes, with componentize-py | Yes, with the Extism kit | With the Extism kit, the test module in Python was 10.6 MB, and in JavaScript 2.4 MB ([Extism in depth](extism.md), measured). The size with componentize-py is **not settled**. One report outside the project says about 17 MB. |

The sizes of Rust and Go modules have no first-party source: **not settled**.

## How fast a module starts

No project gives a number, so the sources settle nothing here. The experiment below gives numbers for one computer.

- Wasmtime says a module can be compiled ahead of time, so that only the start of an instance is left on the path of a call ([fast instantiation](https://docs.wasmtime.dev/examples-fast-instantiation.html), read once). It gives no time.
- wazero says only that its compiler is "often by order of magnitude (10x) or more" faster than its interpreter (README, read once).
- Numbers from other people range from microseconds to a few milliseconds for a small module, measured in ways that were not checked. They are not used here.

A module with a whole JavaScript or Python engine inside is megabytes large. Its start time may be very different from that of a small Rust module. Only a measurement can tell.

## What was measured

An experiment on 2026-12-19 ran the same small module in three builds inside a Go program on wazero 1.12.0. The module does a fetch ("call an API and pick four fields of twelve services") and a check ("ask a feed what is new"). Its only way out is one function of the host, which checks the address and adds the credential.

| Module | Size | Compile, nothing cached | Compile, cached on disk | Start an instance | Start and fetch |
| --- | --- | --- | --- | --- | --- |
| Rust | 76 KB | 22 ms | 1.9 ms | 0.08 ms | 0.9 ms |
| Go, built with TinyGo | 991 KB | 399 ms | 10 ms | 0.28 ms | 2.4 ms |
| Go, built with the Go toolchain | 4385 KB | 899 ms | 31 ms | 2.7 ms | 6.5 ms |

How to read the columns:

- **Compile** happens once for each module. wazero turns the module into machine code. With the result kept on disk, a restart of the program costs the cached time.
- **Start an instance** is what each call costs when no instance is kept: fresh memory for the module.
- **Start and fetch** is what a person would wait for a live card: a fresh instance, the fetch, and the answer. The outside call went to a server on the same computer, which took 0.08 ms from plain Go code. Over the internet the network takes far longer than the module.

What the modules tried, with the same result for all three:

- **A call to a server that is not allowed:** refused, and no request reached that server.
- **The credential:** the test API answers only with the credential. Every fetch got its answer, and no module holds the credential.
- **Running forever, with 300 ms allowed:** stopped after 300 ms.
- **Memory without end, with a limit of 32 MiB:** stopped at the limit.

What a module asks of its host differs:

- The Rust module asks for one function, the one way out.
- The two Go modules also ask for 10 to 17 functions of WASI 0.1: the clock, random numbers, arguments, the environment and open files. The host gave them no folder, no argument and no environment variable, and none of these functions is a network call. But the list is longer, so there is more to keep closed.

What a build costs:

| Build | Time | Size of the container with the tools |
| --- | --- | --- |
| Rust, nothing cached | 3.1 s | 1.42 GB |
| Rust, after a change | 1.0 s | |
| TinyGo | 14.1 s | 2.39 GB |
| Go toolchain | 2.1 s | not measured |

What the experiment does not show:

- **A module in JavaScript or Python.** Such a module has a whole language engine inside. Its build was blocked on the computer of the experiment, so this is still open. Python and JavaScript are the languages an agent writes most easily, so this is the largest gap.
- **A build inside Dagger.** The builds ran in plain containers.
- **An attack on the sandbox.** The limits held for code that misbehaves. This does not show that wazero has no bug.
- **More than one computer and one run.**

The code and the full output are kept outside this repo, on the computer of the experiment.

## What this means for the two open questions

These are the conclusions of the note. They are not decisions.

- **WebAssembly holds up as a way to run what a workflow wrote.** The isolation is real, the one way out can be built in both languages, and with wazero the speed is far inside what a live card needs.
- **Go or Rust is the same choice as own way or standard way.**
  - **Go with wazero** means the own way, for good: wazero will not get components. The cost is a small interface that only Loom has. The gain is one language, no cgo, and the Platform service can be a part of the same program as the kernel.
  - **Rust with Wasmtime** means the standard way: components and `wasi:http`, with a hook that can add a credential. The cost is a second language, and a standard that changed its main version in 2026.
  - **Wasmtime from Go** has the costs of both: cgo, few platforms, and unknown support for components.
- **The standard way matters less here than it seems.** Its gain is that a module runs in other hosts too. A check of a trigger that an agent wrote for Loom has no other host to run in.
- **Extism is worth a try, with one warning.** It gives the plumbing in both languages, and kits for Python and JavaScript. Its own HTTP function cannot add a credential, so Loom would bring its own function for outside calls.

## What to try next

1. Done on 2026-12-20: the same module in JavaScript and in Python, with the Extism kits. The results are in [Extism in depth](extism.md).
2. Build a module inside a Dagger container, to see what the build costs a run.
3. Run the fetch against a real API over the internet.

## Not settled

- The size and the start time of a module in JavaScript or Python.
- The start time of a module in Wasmtime.
- What `wasmtime-go` covers of the component model and of `wasi:http`.
- Whether Spin can run inside another program.
- The security advisories of Wasmtime beyond the one named, and whether wazero has any.
- How a module is debugged.
- How large the container is that builds a module.
