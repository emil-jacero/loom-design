# The numbers of a model call

This is a research note, not a design. It answers two questions of the owner from 2026-12-21:

> I wonder if the APIs like OpenAI and Anthropic are exposing all these metrics, so that I can have insight into if my requests from Loom hit cache or not, and how much.

> I want to look into how we can gather that information in the loom-engine and store it alongside in the journal. Useful for the insight view.

Two words first. The **prompt cache** is a store at the provider of a model. When two requests begin with the same text, the provider reads the shared beginning from this store, at a small part of the price. The **journal** is the record that the engine of Loom keeps of each run. **Insight** is the part of Loom that reads past runs to find what went well and what went badly.

## The short answer

- **Yes, both providers say how much of a request came from the cache.** The numbers come with every answer.
- **Both now also say why a request missed it.** The request must ask for that and name the call before it.
- **The journal already keeps most of this.** Since 2026-12-21 the engine writes the numbers of Anthropic, whole, for each call. It also keeps the full request and the full answer.
- **Three things are not kept today:** the time to the first word, the price on the day of the call, and the provider's own answer to why a call missed the cache. The first and the last can never be worked out later.
- **In a real run the numbers arrived, and they fit together.** One small run with three calls read 65% of its input from the cache.
- **Separate runs share the cache too,** if they send the same text within 5 minutes. Real runs seldom do, so most of the gain comes inside a run.
- **The rest is sums over what is there.** The share that came from the cache, the money and the money saved can be worked out by the reader, also for old runs.
- **Loom can find most reasons for a miss itself,** by comparing a request with the one before it. That needs nothing from the provider, and it works on calls that are already recorded. It was tried here, with no model.
- **A high share from the cache is not the goal.** A run that drags a large context along has a very high share and can still cost more than one that sends little. The number to judge a change by is what a finished run costs.

## What the providers give

| What | [Anthropic](https://platform.claude.com/docs/en/api/messages/create) | [OpenAI](https://developers.openai.com/api/docs/guides/prompt-caching) |
| --- | --- | --- |
| Tokens read from the cache | `cache_read_input_tokens` | `cached_tokens` |
| Tokens written to the cache | `cache_creation_input_tokens`, split into 5 minutes and 1 hour | `cache_write_tokens`, from GPT-5.6 on, split into 30 minutes and 12 hours |
| What "input tokens" means | Only what was **not** in the cache | **All** input, the cached part too |
| Tokens spent on thinking | `thinking_tokens`, a part of the output | Not looked up |
| Why a call missed the cache | [Cache diagnostics](https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics) | [Prompt cache diagnostics](https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics.md) |
| What a call cost | Not in the answer | Not looked up |

- **The same word means two things.** The input tokens of Anthropic leave out the cached part, and those of OpenAI hold it. A sum over both is wrong unless one of them is changed first.
- **[OpenTelemetry](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/client-inference.md) has names for these numbers,** in a first version from 2026-11-21 that is still marked as in development. Its input tokens hold the cached part. It has names for the read, the written and the thinking tokens and for the time to the first piece of an answer. In the page for a model call there is no name for money.

### Why a call missed the cache

Anthropic compares a request with an earlier one that the request names. It answers with the first thing that changed: the model, the system prompt, the tools or an earlier message. It says "unavailable" for other settings, such as the effort. It keeps hashes of a request for a short time, and no text. A request that did not ask is not kept, so the question cannot be asked afterwards.

OpenAI does the same for its Responses API, with more reasons, for models from GPT-5.6 on. With an API key, Dagger calls OpenAI through the older Chat Completions API, so this would not reach Loom as Dagger is today. With a ChatGPT subscription Dagger does use the Responses API.

## What the engine keeps today

This was read in the code of [loom-engine](https://github.com/emil-jacero/loom-engine) on its local main branch.

Every model call of a step goes through the model proxy of the kernel. The proxy writes one entry before the call and one after it.

| Number | In the journal today |
| --- | --- |
| Model, step, start and end, length of the call | Yes |
| How the call ended, and the id that the provider gave it | Yes |
| All token numbers, as Anthropic sent them | Yes, whole. A new field of Anthropic is kept with no change to the engine. |
| The full request and the full answer | Yes, in a table beside the entries |
| Time to the first word | No |
| Price | No |
| Why the call missed the cache | No. The request does not ask. |
| Which call this one goes on from | No, but it can be worked out from the requests |

- **The page of a run shows the numbers of each call,** and one sum of all tokens. That sum adds cached and plain tokens, so it says little about cost.
- **The proxy is the right place to gather this.** Dagger keeps four numbers for a call: input, output, read and written. It drops the split by lifetime and the thinking tokens. For OpenAI it also drops the written tokens.
- **Only Anthropic works today.** The proxy reads only answers in the form of Anthropic, and the kernel takes the settings for other providers away from Dagger.
- **The snapshot of a run leaves the full requests out.** So anything that is worked out from the requests should be written into the entry, or a snapshot loses it.

## What was tried

First, an experiment put a small proxy between [Dagger](https://dagger.io) and a stand-in for the API of Anthropic. No model was called. The stand-in acts out a cache, so its tokens and dollars say nothing about a real bill. What the experiment does show is how Dagger builds its requests, and what a proxy can do with them.

- **Dagger's requests are good for the cache.** Each call that went on from another began with that whole call, byte for byte. Only the mark for the cache moves along. Eight launches sent the same tools and the same system prompt, so a second launch could read what the first one wrote. Dagger marks two places for the cache in each request: the end of the system prompt and the end of the last message. It asks for the lifetime of 5 minutes.
- **The proxy can ask Anthropic's question for Dagger.** It added the field to each request, and Dagger took the answer with the extra field in it.
- **The proxy can tell which call goes on from which.** It looks for the earlier call that shares the most messages. Two conversations of one launch at the same time were kept apart.
- **A comparison of two requests found each planted change:** the model, the system prompt, the tools, an earlier message and the effort. It also saw that a moved cache marker is no change.
- **It has one blind spot.** When the whole history was thrown away, the next call looked like a new conversation, and no reason was given.
- **The sums work.** For each launch the report gave the share from the cache, the money paid, the money without a cache, and the money saved.

### One real run

The owner then asked for one small real run. A copy of the engine ran one step with three calls to Claude Sonnet 5.5, on a made-up flaw. The calls went through the local proxy of the owner. These are the numbers in the journal:

| Call | Read from the cache | Written to it | Plain | Output | Of that, thinking | Time |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 4,221 | 4 | 196 | 0 | 2.2 s |
| 2 | 4,221 | 240 | 4 | 201 | 159 | 3.6 s |
| 3 | 4,461 | 221 | 4 | 77 | 11 | 1.6 s |

- **The numbers fit together.** Each call read just what the calls before it had read and written: 4,221, and then 4,221 and 240 more.
- **Every field of the page of Anthropic for tokens and cache was there,** with the split by lifetime, the thinking tokens, the speed and the region. One more field came that the page does not list, `iterations`. The journal kept it too. A reader must not add it to the sum, because it holds the same tokens once more.
- **Dagger's own count gave the same four sums,** without the split and the thinking.
- **At list price the run cost about 1.7 cents, and 3.1 cents with no cache.** That is 45% less. The first call alone was dearer than with no cache, because it only wrote.
- **A failed call is recorded too.** Two earlier tries were refused, because the login of the local proxy had ended. The journal held the status, the text of the error and the id of the request.
- **One thing this cannot show:** whether the local proxy changes a request on its way. The journal holds what left the engine, and not what reached Anthropic. If the two differ, a reason for a miss that Loom works out from its own requests can be wrong.

### Do separate runs share the cache?

The owner then asked if the cache would hit when the same run is made again, or when two runs with the same prompt go in parallel. Seven more runs of the same step answered it on 2026-12-21. Each had its own store and its own proxy of Loom, and all of them used one Dagger engine. This is the first call of each run. The two calls after it always read what their own run had stored.

| Run | Started | Read from the cache | Written to it |
| --- | --- | --- | --- |
| The flaw of the first real run, 5 minutes and 19 seconds after its entry was last used | 22:41:56 | 0 | 4,221 |
| The same again, 9 seconds later | 22:42:05 | 4,221 | 0 |
| Two of the same in parallel | 22:42:13 | 4,221 each | 0 |
| Another flaw | 22:42:22 | 0 | 4,262 |
| Two in parallel with a text that was new | 22:42:30 | 0 each | 4,221 each |

- **Separate runs do share the cache.** It belongs to the workspace of the account at the provider, and not to a run. The input of the repeated run cost 81% less than that of the run before it.
- **An entry lives 5 minutes from its last use,** as [Anthropic says](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). After 5 minutes and 19 seconds it was gone.
- **Two new calls at the same time both pay to write.** An entry can be read only once the first answer has started. If Loom starts many steps at once with the same long start, it is cheaper to let one go first.
- **Two runs of one workflow with different questions shared nothing here.** They have the tools and the system prompt in common. Those are likely shorter than the 512 tokens that Sonnet 5.5 needs before it caches anything. A step with a longer fixed start could gain between runs.
- **The first call was not faster with the cache,** about 2 seconds either way. 4,221 tokens are few. A large context was not tried.

The code is in [research/experiments/model-call-numbers](https://github.com/emil-jacero/loom-design/tree/main/research/experiments/model-call-numbers).

## The price is the hard part

No answer of Anthropic says what the call cost. So Loom needs a list of prices, and such a list gets old.

- **Dagger carries a list,** from the open project [catwalk](https://github.com/charmbracelet/catwalk). Its command uses it to show a cost.
- **That list is behind.** The one in Dagger v1.0.0-beta.28 is from 2026-09-22. It has Claude Opus 5.5, and not Opus 5.6, Sonnet 5.5 or Haiku 5.5. The newest one that was found, from 2026-11-30, has Sonnet 5.5 and still not the other two.
- **An unknown model costs nothing in Dagger's sum.** The code gives 0 for a model that is not in the list. That is the worst answer, because it looks like a fact. Loom should say "price not known".
- **A price is more than one number for each model.** Anthropic has its own price for a write of 5 minutes, a write of 1 hour, a read and an output. Haiku 5.5 has a higher price for a long prompt. Fast mode and a fixed region change the price too. The answer names the speed and the region, so the sum can be made.
- **A saving can be a loss.** A write of 5 minutes costs 1.25 times the plain price. A call whose cache is never read costs more than one with no cache. The sum must be able to show that.

## What Insight could show

| Level | What | What it tells the person |
| --- | --- | --- |
| One call | Tokens read, written and plain. Time to the first word. The reason for a miss. | What happened here |
| One step or one run | Share from the cache, money paid, money saved, calls that missed and why | Where the money of this run went |
| One workflow over many runs | The cost of a finished run, and the share from the cache of each step, for each version of the workflow | Whether a change made it better or worse |

Two lines matter more than any chart: **"This version costs more for each finished run than the last one"** and **"This step stopped reading from the cache, because its system prompt now changes on every call"**.

A miss has a reason even when nothing changed. These can be told from the journal too:

- **Too late.** More than 5 minutes went by since the last call that used the entry. A long tool call does this. A gate does it as well, when the step after it begins with the same text.
- **Too early.** Two calls went out at the same time. An entry can only be read once the first answer has begun.
- **Too short.** Anthropic does not cache a short prompt, and gives no error. The limit is 512 to 4,096 tokens, by model.

## A proposal

This is the view of this note, and nothing in the engine was changed. One thing is decided: the owner put the three new fields into milestone 5 of the engine, gateway and secrets, on 2026-12-21.

**Write these into the entry of a call:**

1. **The time to the first word.** The proxy sees it pass by, and nobody can work it out later.
2. **The call this one goes on from, and what changed since then.** This is Loom's own comparison. It can be made later too, but only while the full requests are kept.
3. **The prices on the day of the call, with the date of the list,** or that the price was not known.

**Work these out when they are read, and store no sum:** the share, the money, the money saved, and the reasons too late, too early and too short. A sum that is stored is wrong for ever when its formula was wrong.

**Keep the numbers of the provider as they came,** as the engine does now. Bring them to one meaning when they are read: input is everything, and the cached part is a part of it. That is also what OpenTelemetry says.

**Begin with Loom's own comparison, and add the question to Anthropic later, if at all.** The own comparison works on calls that are already recorded, needs nothing from the provider, and changes nothing in the request. A provider with another form of request needs its own small reader. The answer of Anthropic is a good check on it, but it needs a change to every request, and it lets Anthropic keep hashes of the requests for a short time.

**Where it belongs in the roadmap of the engine:** the three new fields go into milestone 5, because that milestone changes the same proxy. A run that is made before them never gets its time to the first word. The sums of one run could go on the page of the run. "The cost of each run" is already in milestone 11. The view over many runs is Insight, in the Lab. The roadmap of the engine does not name the three fields yet.

## What is still open

- What does Loom do when a proxy behind it changes the requests? Then the question to Anthropic is the better witness of a miss, because Anthropic compares what it got.
- Which list of prices does Loom use, who keeps it new, and can a person correct a price?
- What does a subscription cost? A person who pays by the month has no price for a call. Then the money is only a measure for comparing runs.
- How are the full requests thrown away one day, when old runs take too much room? What was worked out from them must be in the entry by then.
- How does this look for a small open model on the person's own computer, which has no price and may report no cache?
- Is the share from the cache worth a warning by itself, or only when the cost of a run goes up with it?

## How this was made

- The pages of Anthropic on the Messages API, prompt caching, cache diagnostics and prices, and the two pages of OpenAI on prompt caching, were read on 2026-12-21. The pages of OpenAI were read through a tool that sums a page up, so its field names should be checked before code is written.
- The code of the engine was read, and not changed. Dagger's source was read at `v1.0.0-beta.28`, commit `856a3da`.
- The two versions of catwalk were downloaded and their lists were compared with a program.
- The experiment and the real runs were made on 2026-12-21 with Dagger engines of their own, which were removed after. The real runs used the engine at commit `30e019e` with one step changed.
- An earlier report on prompt caching, from 2026-11-18, is in the workspace of Loom and in no public repo.
