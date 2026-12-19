# Extism in depth

This is a research note, not a design. [Extism](https://github.com/extism/extism) is a ready-made layer for running small WebAssembly programs inside a larger program. The note [WebAssembly for what a workflow wrote](webassembly-for-workflow-code.md) found it worth a closer look. This note asks:

> What does Extism give the Platform service that the bare runtime does not, and what does it cost?

## The short answer

- **It works, and it costs no speed.** The test module as an Extism plugin started and made its fetch in 2 to 7 ms, the same as on the bare runtime.
- **Its gain is the kits for JavaScript and Python.** For a module in Go or Rust, Extism adds little that Loom needs.
- **That gain is real.** A plugin in JavaScript started and made its fetch in 2.2 ms, and one in Python in 4.2 ms. Both are faster than the module built with the Go toolchain.
- **The language engine inside costs size, not start time.** The Python plugin is 10.6 MB, and its first compile takes 1.8 seconds. After that the compiled form is cached.
- **Its own HTTP function must stay closed.** It cannot add a credential, and the host cannot replace it. Loom would hand a plugin its own function for outside calls.

## The words

- **A plugin** is the small program: one WebAssembly module.
- **The host** is the larger program that runs plugins. Here that is the Platform service.
- **A host function** is a function of the host that a plugin may call.
- **A kit** is the library that a plugin is written with. Extism calls it a PDK, a plug-in development kit. There is one for each language.
- **An SDK** is the library that the host uses to run plugins. There is one for each language of a host.
- **The manifest** is the description of a plugin that the host gives the SDK: where the module is, and its limits.

## How Extism works

- **A plugin is a plain module.** It is "ultimately a WebAssembly Module" ([plug-in concept](https://extism.org/docs/concepts/plug-in/), read once). It is not a component, and the makers have ruled the component model out for now ([issue 666](https://github.com/extism/extism/issues/666), checked).
- **Bytes in, bytes out.** WebAssembly itself passes only numbers. Extism adds a small set of functions through which a plugin reads its input, writes its output and passes text or bytes to a host function. This is most of what a kit hides.
- **The host in Go runs on wazero.** The Extism Go SDK 1.7.1 uses wazero 1.9.0 (seen in the experiment). wazero itself is at 1.12.0.
- **The host in Rust runs on Wasmtime**, with the older WASI 0.1 only ([Cargo.toml](https://github.com/extism/extism/blob/main/runtime/Cargo.toml), checked).
- **Hosts and kits exist for many languages.** SDKs for Go, Rust, Python, Node, Java, .NET and more, and kits for Rust, JavaScript, Python, Go, C, Zig and more ([README](https://github.com/extism/extism), read once).

## What was measured

The experiment of 2026-12-19 and 2026-12-20 ran the same test module as an Extism plugin in three languages: in Go, built two ways with the Extism Go kit 1.1.3, in JavaScript with the kit 1.7.0, and in Python with the kit 0.1.5. The host was a Go program with the Extism Go SDK 1.7.1. The module does a fetch ("call an API and pick four fields of twelve services") and a check ("ask a feed what is new").

| Plugin | Size | Compile once | Compile, cached on disk | Start an instance | Start and fetch |
| --- | --- | --- | --- | --- | --- |
| Go, built with TinyGo | 1001 KB | 431 ms | 10 ms | 0.11 ms | 2.3 ms |
| Go, built with the Go toolchain | 4404 KB | 1018 ms | 31 ms | 1.2 ms | 7.2 ms |
| JavaScript | 2430 KB | 421 ms | 16 ms | 0.62 ms | 2.2 ms |
| Python | 10640 KB | 1834 ms | 64 ms | 2.5 ms | 4.2 ms |

"Compile once" is the time the host needs to turn a plugin into machine code, the first time it sees it. The host keeps the result on disk, and the next column is the time with that result at hand.

On the bare runtime the Go module took 2.4 ms and 6.5 ms for a start and a fetch. So Extism costs no time that matters.

With an instance that is kept, a fetch took 1.1 to 1.7 ms in all four plugins. So the language matters for the start, and hardly for the work.

### Why a plugin with an engine inside starts fast

A JavaScript or Python plugin holds a whole language engine. Starting such an engine takes time. The kits avoid that time: when a plugin is built, the tool starts the engine once, loads the code, and saves the memory of that moment into the plugin ([JavaScript kit](https://github.com/extism/js-pdk), [Python kit](https://github.com/extism/python-pdk), both checked). The tool that does this is Wizer. So an instance starts with the engine already running.

## What was found by running it

Each point below was seen in the experiment, with the Go SDK 1.7.1.

- **The host's own function works as the one way out.** The plugin called `call_out`, a function of the test host. The host checked the address, added the credential and made the call. A call to a server that is not allowed was refused, and no request reached that server.
- **The built-in HTTP function is closed unless hosts are named.** With no list of allowed hosts, and with an empty list, the call was refused. The docs say that no list allows every host ([manifest](https://extism.org/docs/concepts/manifest/), checked). The Go SDK does not behave so. Other SDKs may.
- **A refused call ends the whole plugin call.** The plugin cannot catch the refusal and go on. The host gets an error.
- **The built-in function sends no credential.** With the test API on the list, the call reached the API and came back as 401, "no credential".
- **The list of allowed hosts knows names, not ports.** The Go code compares only the name of the host ([host.go](https://github.com/extism/go-sdk/blob/main/host.go), checked in the source). A plugin that may call one service on a computer may call every port of it.
- **The host cannot replace the built-in function.** A host function with the same name was refused when the plugin was made.
- **One trap in the limits.** With a limit on memory and no limit on the size of an HTTP answer, every answer of the built-in function failed as "too large".
- **The time limit and the memory limit work.** A loop was stopped at its 300 ms, and a memory grab at its 32 MiB. The time limit works only when the manifest names one ([plugin.go](https://github.com/extism/go-sdk/blob/main/plugin.go), checked in the source).
- **All of this holds for JavaScript and Python too.** Both plugins got their answers through `call_out`, both were refused the server that is not allowed, and both were stopped at 300 ms and at 32 MiB. The memory limit shows inside the plugin as an error of its own language, "out of memory", and the call then fails.

What follows for Loom: leave the list of allowed hosts empty, so the built-in function stays closed, and hand each plugin Loom's own function for outside calls.

## The kits, language by language

| Language | How a plugin is built | State |
| --- | --- | --- |
| Go | The Go toolchain, or TinyGo for a smaller plugin | Built and measured here |
| Rust | The crate `extism-pdk` | Not built here |
| JavaScript | The tool `extism-js`. It puts the engine QuickJS inside the plugin, and it needs the tools of binaryen. | Built and measured here. Kit 1.7.0 of 2026-08-17. |
| Python | The tool `extism-py`. It puts a Python engine inside the plugin, and it needs the tools of binaryen. Only packages in pure Python work. | Built and measured here. Kit 0.1.5 of 2025-04-16, the last release. |

The versions and dates come from the release lists of the kits on GitHub, read on 2026-12-19. The notes on JavaScript and Python come from the READMEs of the kits ([JavaScript](https://github.com/extism/js-pdk), [Python](https://github.com/extism/python-pdk), read once).

The Python kit has had no release for 20 months. That is a warning for the language an agent writes most easily. It still builds a plugin that works, as of 2026-12-20.

Three things were seen while the two build tools were set up:

- **The tool of the JavaScript kit needs a new system.** It did not start on Debian 12, whose C library is too old for it. It started on Debian 13.
- **The install scripts expect a person at a computer.** Each calls `sudo`, and the script of the Python kit always takes the newest release. A build for Loom would fetch the tools by version itself.
- **The build tools are large.** The image with the tools was about 875 MB for each language. The install script leaves the whole of binaryen in it, so a careful build would be smaller.

## How well Extism is kept

- **One company makes it:** Dylibso ([docs](https://extism.org/docs/concepts/plug-in/), read once).
- **The runtime is alive:** version 1.42.0 is from December 2026 ([releases](https://github.com/extism/extism/releases), read once).
- **The Go SDK is behind its runtime:** it uses wazero 1.9.0, and wazero is at 1.12.0 (seen in the experiment).
- **XTP**, the paid product of the same company on top of Extism, is said to be wound down. Only pages of other people say so: **not settled**.

## Extism and the other systems

An Extism plugin is not likely to run on wasmCloud or on another system that is built for components. See [Serverless and functions as a service](serverless-and-functions.md).

## What this means

These are the conclusions of the note. They are not decisions.

- **For modules in Go or Rust, the bare runtime is enough.** It is as fast, it is one dependency less, and a Rust module then asks its host for exactly one function.
- **Extism earns its place through JavaScript and Python, and the measurement supports it.** Passing text between a host and a language engine inside a module is real work, and the kits have done it. An instance starts in under 3 ms.
- **JavaScript is the stronger of the two.** Its plugin is a quarter of the size, its kit is kept, and an instance of it starts four times as fast. Python works today, on a kit that looks unkept.
- **The cost that is left is the first compile.** A new Python plugin needs 1.8 seconds before its first run, and a JavaScript plugin 0.4 seconds. For code that an agent writes once and that then runs many times, that is small.
- **Either way the outside call is Loom's own function.** Extism does not change that part of the design.

## Not settled

- How long the build of a plugin in JavaScript or Python takes. It was not timed.
- Whether the Python kit is still kept. It builds and works; it has no new release.
- Why the tool from the release 1.7.0 of the JavaScript kit names itself 1.6.1.
- How the built-in HTTP function treats "no list" in the SDKs for other languages.
- What became of XTP.
- A plugin in Rust with the Extism kit: not built here.
