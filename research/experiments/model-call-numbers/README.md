# The numbers of a model call

This folder holds the code of an experiment from 2026-12-21. The note [The numbers of a model call](../../model-call-numbers.md) says what it means.

**The question:** which numbers can the model proxy of the kernel write down for each call that [Dagger](https://dagger.io) makes, and can Loom itself say why a call missed the prompt cache?

**No model was called in the main experiment.** One real run was made after it, see the last part. A stand-in for the API answers. It acts out a prompt cache and counts four bytes as one token. So the token numbers and the dollars in `outcome.txt` show that the sums work. They say nothing about a real model or a real bill.

## What is here

| File | What it is |
| --- | --- |
| `standin.py` | The stand-in for the Messages API of Anthropic, with an acted cache |
| `proxy.py` | A small proxy between Dagger and the stand-in. It writes one line for each call. |
| `compare.py` | Compares two requests and names the first thing that changed |
| `planted.py` | Changes a request of Dagger by hand and asks `compare.py` what changed |
| `report.py` | Works out the shares and the dollars from the lines of the proxy |
| `run.sh` | Starts a Dagger engine of its own, runs eight launches, and removes the engine |
| `outcome.txt` | The output of the run |

Run it with `sh run.sh`. It needs docker, python3, git and the dagger command.

## What was tried

| Launch | What was planted | What the comparison said |
| --- | --- | --- |
| `three` | Nothing. Three calls, one of them with a tool. | No change |
| `again` | Nothing. A second launch with the same start. | No change, and it read the start that the first launch wrote |
| `system` | A second system prompt between two calls | `system_changed` |
| `effort` | Another effort between two calls | `settings_changed` |
| `model` | Another model between two calls | `model_changed` |
| `unpriced` | A model that is not in the price list | `model_changed`, and no sum of money |
| `history` | The history thrown away between two calls | Nothing: the second call looks like a new conversation |
| `both` | Two conversations of one launch at the same time | No change, and each second call was tied to the right first call |

Changed tools and an edited message were planted by hand, in a request that Dagger had sent. The last part of `outcome.txt` shows the answers. That part was added after the main run and ran on the requests which that run had kept.

## One real run

The owner asked for one small real run on 2026-12-21, to see if the numbers arrive whole in the journal of the engine. **It calls a model.** It is in `real-run/`.

| File | What it is |
| --- | --- |
| `step.patch` | What was changed in a copy of [loom-engine](https://github.com/emil-jacero/loom-engine) at commit `30e019e`, which was not pushed at that time: the step that rates a flaw asks two more questions, so that the run has three calls |
| `question.py` | The input: a made-up flaw in a made-up program |
| `run.sh` | Starts a Dagger engine of its own, makes the run, and removes the engine |
| `read.py` | Reads the numbers out of the journal and works out the sums |
| `outcome.txt` | What `read.py` printed |
| `reuse.sh` | Seven more real runs, to see if one run reads what another run put into the cache |
| `reuse.py`, `reuse-outcome.txt` | Prints one line for each call of the seven runs, and what it printed |

The first two tries got no answer, because the login of the local proxy had ended. The third run is the one in `outcome.txt`.
