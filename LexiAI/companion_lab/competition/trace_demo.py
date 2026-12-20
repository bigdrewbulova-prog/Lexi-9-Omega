"""Bounded synthetic-input comparison for the Lexi.PHYS Companion Lab.
Run from companion_lab with python -m competition.trace_demo.
Offline fixtures never contact Sentry or a model; live requires explicit flags.
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path
from app.services.ollama import parse_frames, fetch_wire

AGENT = "Lexi.PHYS stream integrity"
PROMPT = "Synthetic engineering exercise: state the area of a 3 by 4 mm rectangle in one sentence."
FIXTURE = [
    b'{"message":{"role":"assistant","content":"The area is "},"done":false}\n',
    b'{"message":{"role":"assistant","content":"12 mm2."},"done":true,"done_reason":"stop"}\n',
]

def validate_reply(reply):
    # Workflow tool: not a model-selected external action.
    if not reply.strip() or reply.lstrip().startswith("{"):
        raise ValueError("Transport envelope is not assistant text")
    return {"valid": True, "text_bytes": len(reply.encode("utf-8"))}

@contextlib.contextmanager
def span(sdk, operation, name, **attributes):
    if sdk is None:
        yield None
        return
    with sdk.start_span(name=f"{operation} {name}", attributes={
        "sentry.op": f"gen_ai.{operation}",
        "gen_ai.operation.name": operation,
        "gen_ai.agent.name": AGENT, **attributes}) as active:
        try:
            yield active
        except Exception as exc:
            active.status = "error"
            active.set_attribute("error.type", type(exc).__name__)
            raise

def annotate(active, values):
    if active is not None:
        for key, value in values.items():
            if value is not None:
                active.set_attribute(key, value)

def run_case(mode, model, live=False, sdk=None):
    if sdk is None:
        return _run_case(mode, model, live, None)
    with sdk.new_scope() as scope:
        scope.set_new_propagation_context()
        return _run_case(mode, model, live, sdk)

def _run_case(mode, model, live, sdk):
    start = time.perf_counter_ns()
    receipt = {"case": mode, "provider": "ollama" if live else "offline fixture",
               "model": model if live else None, "run_id": str(uuid.uuid4()),
               "input_tokens": None, "output_tokens": None, "model_ms": None,
               "tool_ms": None, "valid": False, "error": None,
               "inference_api_cost_usd": 0 if live else None,
               "cost_note": "Local inference has no per-token API fee; electricity/hardware not measured."
                           if live else "No inference occurred."}
    with span(sdk, "invoke_agent", AGENT, **{"lexi.case": mode}) as agent:
        if agent is not None:
            receipt["trace_id"] = str(agent.trace_id)
        try:
            model_start = time.perf_counter_ns()
            with span(sdk, "chat", model, **{"gen_ai.provider.name": "ollama",
                                            "gen_ai.request.model": model}) as model_span:
                lines = fetch_wire([{"role": "user", "content": PROMPT}],
                    url="http://127.0.0.1:11434/api/chat", model=model,
                    options={"temperature": 0, "num_predict": 64}) if live else FIXTURE
                result = parse_frames(lines)
                if live:
                    receipt["input_tokens"] = result.input_tokens
                    receipt["output_tokens"] = result.output_tokens
                    annotate(model_span, {
                        "gen_ai.response.model": model,
                        "gen_ai.usage.input_tokens": result.input_tokens,
                        "gen_ai.usage.output_tokens": result.output_tokens})
                receipt["frame_count"] = result.frames
                receipt["wire_bytes"] = result.wire_bytes
                reply = ("".join(line.decode("utf-8", errors="ignore") for line in lines).strip()
                         if mode == "baseline" else result.text)
            receipt["model_ms"] = round((time.perf_counter_ns()-model_start)/1e6, 3) if live else None
            receipt["reply_bytes"] = len(reply.encode("utf-8"))
            receipt["reply_sha256"] = hashlib.sha256(reply.encode("utf-8")).hexdigest()
            tool_start = time.perf_counter_ns()
            try:
                with span(sdk, "execute_tool", "validate_reply", **{
                    "gen_ai.tool.name": "validate_reply"}) as tool_span:
                    validated = validate_reply(reply)
                    annotate(tool_span, {"lexi.valid": validated["valid"]})
                receipt["valid"] = True
            finally:
                receipt["tool_ms"] = round((time.perf_counter_ns()-tool_start)/1e6, 3)
        except Exception as exc:
            # Do not report exception text, prompts, reply text, or secrets to Sentry.
            receipt["error"] = type(exc).__name__
            if agent is not None:
                agent.status = "error"
                agent.set_attribute("error.type", type(exc).__name__)
        annotate(agent, {"lexi.valid": receipt["valid"], "lexi.case": mode,
                         "lexi.reply_bytes": receipt.get("reply_bytes")})
    receipt["total_ms"] = round((time.perf_counter_ns()-start)/1e6, 3)
    return receipt

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Use installed local Ollama model")
    parser.add_argument("--sentry", action="store_true", help="Send synthetic-run metadata only")
    parser.add_argument("--model", default="qwen3:1.7b")
    parser.add_argument("--output", default="trace-results.json")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,100}", args.model):
        parser.error("Invalid model name")
    sdk = None
    if args.sentry:
        if not args.live or not os.environ.get("SENTRY_DSN"):
            parser.error("--sentry requires --live and SENTRY_DSN set locally")
        import sentry_sdk as sdk
        sdk.init(dsn=os.environ["SENTRY_DSN"], traces_sample_rate=1.0,
                 default_integrations=False, auto_enabling_integrations=False,
                 data_collection={"gen_ai":{"inputs":False,"outputs":False}},
                 environment="lexi-synthetic-competition")
    results = [run_case(mode, args.model, args.live, sdk) for mode in ("baseline","fixed")]
    if sdk:
        sdk.flush(timeout=10)
    expected = (results[0]["error"] == "ValueError" and results[1]["valid"])
    tokens = all(r["input_tokens"] is not None and r["output_tokens"] is not None for r in results)
    report = {"proof_mode": "live local model" if args.live else "offline synthetic fixture",
              "sentry_flush_requested": bool(sdk), "sentry_ingestion_verified": False,
              "expected_comparison": expected, "live_token_counts_available": args.live and tokens,
              "results": results}
    output = json.dumps(report, indent=2)
    Path(args.output).write_text(output+"\n", encoding="utf-8")
    print(output)
    return 0 if expected and (not args.live or tokens) else 1

if __name__ == "__main__":
    sys.exit(main())
