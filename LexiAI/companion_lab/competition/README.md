# Athena Kami competition sprint — Lexi.PHYS stream integrity
**Status:** local parser repair and SDK envelope acceptance passed; live model, dashboard ingestion and contest publication pending.

## Why this bug
At public baseline `bfb71e97cab1d5b47bee174fa0d060e14ed3f080`, Companion Lab's Ollama adapter yielded entire NDJSON lines. The chat router joined them and stored the resulting transport envelopes as assistant content. The patch keeps the existing chat generator interface, assembles valid assistant text, requires a terminal completion frame and rejects malformed, oversized or incomplete streams. It does not repair cross-conversation memory or validate the model's mathematical accuracy.

## Reproduce in an isolated checkout
From `LexiAI/companion_lab` (Python 3.10+):
```sh
python3 -m venv .competition-venv
source .competition-venv/bin/activate
python -m pip install -r requirements-competition.txt
python -m unittest discover -s tests -p 'test_*integrity.py' -v
python -m unittest discover -s tests -p 'test_sentry_transport.py' -v
python -m competition.trace_demo --output /tmp/lexi-offline-results.json
```
This environment intentionally excludes the full web-app dependency set, which has not been tested here. The fixture sends no network requests and has no model token measurements. A separate SDK test intercepts its envelopes in memory and asserts two independent traces, each with one agent span, one model span, and one validation tool span; mock token counts and failure status are test assertions, not real traces.

## Live competition gate
On the Alienware/Kali host, check `ollama list` and that the service is running with the installed local model. The demo calls only the local endpoint at 127.0.0.1:11434, with the same fixed synthetic prompt and bounded generation in each case. It uses two actual model requests, not a replay of one, so different raw responses are possible. The validation tool checks transport integrity, not semantic answer correctness. No real user memory is read or written.

Create/select a **free** Sentry Python project, set its DSN in the shell without placing it in Git, then run:
```sh
read -r -s -p 'Sentry DSN: ' SENTRY_DSN; printf '\n'
export SENTRY_DSN
python -m competition.trace_demo --live --sentry --model qwen3:1.7b --output /tmp/lexi-live-results.json
unset SENTRY_DSN
```
Optional first run with `--live` alone for a local check. Do not present this check as Sentry evidence. The SDK sends span names, timings, model metadata, provider-reported counters and status. Prompt and output content are omitted, default integrations are disabled; no logs are enabled. Sentry ingestion is **never** assumed merely because flush returned. Use the JSON trace IDs to find both traces in Sentry's AI Agents dashboard; confirm real input/output token counters, model and validation tool spans, failed baseline validation and successful fixed validation. Capture screenshots of both (redact account/project identifying material as appropriate). Record a real video showing the model running and the traces. Local inference has no per-call model API fee; hardware and power costs are not measured. If any gate fails, do not submit unsupported claims.

## Acceptance results
- Python 3.12.16, Linux; SDK 3.1.0.
- 14 parser/fixture tests passed; 1 SDK in-memory transport test passed.
- Fixture: 156 bytes of raw JSON vs 19 bytes of assistant text; baseline rejected, fixed accepted.
- Separate SDK mock confirms span shape, error status and serialization of fixture counts. No Sentry server traffic.
- Live inference, actual token/cost/latency, full app installation, cloud ingestion and public demo remain pending.

## Contest queue (verified as of 2026-12-20)
- **Sentry Agent Tracing — priority:** December 27, 11:59 PM PST (December 28, 1:59 AM CST). One entry. Three awards of $1,000; real trace screenshots and demo required. AI assistance allowed; disclose authoring and test assistance. [Official challenge](https://dev.to/challenges/sentry-2026-12-02). Do not publish until actual model and dashboard evidence is complete.
- **ContextCon — next:** registration confirmed in HackerEarth's December 8 email; ends January 17, 2027 at 9:30 AM PST (11:30 AM CST). Next: verify Meko rules/integration; demonstrate persistent scoped memory across restart, access isolation, real sponsor integration, and benchmark. Parser patch is only one prerequisite.
- **Decentralize AI — Round 2:** open through March 2027 per [organizer FAQ](https://decentralizeai.tech/faq). Submit public-safe building story with working evidence, then bounded Nosana experiment only if authorized credits/access are available. No spend, permanent upload, or sponsor deployment authorized by this code.
- **Google Track AI / PLE — gated:** verify exact competition eligibility and deadlines; Docker, gated dataset and official-model evaluation credentials still required. No official scores or eligibility claims.

Sources: [Sentry Python 3.x manual instrumentation](https://docs.sentry.io/platforms/python/agent-tracing/manual-instrumentation/), [Ollama streaming](https://docs.ollama.com/capabilities/streaming), [DEV launch announcement](https://dev.to/devteam/join-the-sentry-agent-tracing-challenge-3000-in-prizes-across-three-winners-45a4).
