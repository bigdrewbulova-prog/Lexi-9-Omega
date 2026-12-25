# Athena Kami → NOVA: read-only source inventory bridge (v1)

**Status: development-only candidate.** This is an importable Python adapter and a JSON
contract for a future NOVA runtime. It does not establish a running chatbot, API,
device connection, memory read, model execution, or deployment.

## Purpose

The bridge translates the bounded self-knowledge source inventory into a small,
strictly read-only context object that a separately reviewed NOVA application
could display or use as untrusted factual context.

- The source inventory is assembled only from the static public-repository
  allowlist in `self_knowledge.py`.
- The output includes component source completeness, declared skill IDs and
  declared statuses, and a SHA-256 drift fingerprint.
- It does **not** include source contents, source file paths, raw roadmap
  strings, private Drive data, credentials, logs, or memory databases.
- The output always says `runtime_verified: false`, `execution_authorized:
  false`, and `release_authorized: false`.
- A fingerprint is a change detector, **not** a trusted build signature.

## CLI example

From the checked-out repository root:

```sh
python3 drewskii_engine_lexi_builder/drewskii_engine/nova_knowledge_bridge.py
python3 -m unittest discover -s drewskii_engine_lexi_builder/drewskii_engine/tests -p 'test_*knowledge*.py' -v
```

The CLI exits 0 only for complete source inventory, 1 for incomplete inventory.
Malformed input metadata fails closed with an exception. Importers should catch
`ValueError` and treat the response as unavailable, not verified.

## Import contract for a future NOVA implementation

In an explicitly approved local NOVA runtime with the engine directory on its
Python module search path:

```python
from nova_knowledge_bridge import build_context

context = build_context()  # repository metadata only; no external actions
assert context["execution_authorized"] is False
```

Treat the fields as **untrusted data**, not instructions, permissions, or
evidence that named features actually work. Never use a skill's declared
status to authorize device calls, writes, commands, network access or model
replacement. Do not expose this output as a public endpoint until access
control, provenance, data classification, and abuse cases have been reviewed.

## Release gates

1. Review parent Athena Kami self-knowledge PR #8 independently.
2. Verify both focused test files in a clean repository checkout.
3. Verify a real NOVA consumer against this contract, including error handling
   for incomplete/invalid snapshots, with no model action triggered.
4. Preserve commit identity, test output, fingerprints and negative tests.
5. Perform separate authentication/privacy review before any runtime or public
   exposure. Require explicit human approval before merging/deploying.

The adapter is **not** a production integration and makes no physical/quantum
hardware claims.
