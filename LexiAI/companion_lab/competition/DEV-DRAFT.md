# Debugging an AI companion that stored transport envelopes instead of answers
**DRAFT — not a valid submission until live evidence exists. AI-assisted engineering/writing.**
Tags for DEV: devchallenge, sentrychallenge.

## What I built
Lexi.PHYS is the engineering companion in Lexi-9-OMEGA, a local-first AI workbench. In the public Companion Lab, the Ollama adapter returned raw streamed JSON to a router that stored the joined data as assistant text. This sprint adds a bounded parser and a narrowly scoped comparison agent with an output-validation tool.

## Demo
Pending: real screen capture of a local Ollama model and the two Sentry traces. Link the reproducible code and video after verifying them.

## Code
Repository: https://github.com/bigdrewbulova-prog/Lexi-9-Omega

## How I traced my agent with Sentry
Python SDK 3.1.0; a parent agent span encloses the model request and a sibling validation-tool execution. Model usage comes from Ollama's terminal response counters. The trace records metadata, not prompt/reply text, and uses explicitly synthetic inputs. Actual dashboard linkage is pending.

## What the traces showed
Offline tests reproduced the raw wire-data bug, 156 bytes vs 19 bytes for the two-frame fixture. Fourteen parser checks and one in-memory SDK envelope check passed. The SDK test is not a live model call, nor evidence of Sentry ingestion.

Pending: actual live comparison, trace IDs, input/output tokens, latency, local API fee vs unmeasured electricity/hardware cost, and screenshots. Do not claim fixture timing as model latency. Explain how the model call can succeed while the downstream validation tool fails, and how normalizing the stream resolves that particular failure.

## Traces and screenshots
Pending. Add real dashboard screenshots and demo only after confirming both traces in your project.

## Bonus
The validation failure is visible separately from the model call. This is a deterministic application workflow tool rather than a model-selected tool. Conversation continuity and scoped memory are subsequent milestones; no Conversations evidence is claimed.

Disclosure: Andrew Q. Westrum owns Lexi-9-OMEGA; ChatGPT/Athena Kami assisted with implementation, regression tests and drafting. Founder to review and add genuine live run observations before posting.
