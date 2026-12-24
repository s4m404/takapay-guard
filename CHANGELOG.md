# Changelog

All notable changes to this package. Versions follow
[semantic versioning](https://semver.org/); before 1.0, a minor version
(0.2, 0.3, ...) may change the policy format or the Python API.

## 0.1.0

First release, as `agent-provenance` (called takapay-guard during
development).

### Added

- `Guard`, the policy engine: records the user's request, trusted lists
  and every untrusted tool result, then checks each sensitive tool call.
  Checks: a value must come from the user or a trusted list; an amount
  must come from the user or from the payee's own message; amounts from
  the same payee must agree; untrusted codes (OTP, PIN) must not leave in
  an outgoing message. Bangla digits, spaced-out codes, `+88` numbers and
  dates are handled.
- YAML policy format, version 1, with strict validation (`PolicyError`)
  and three actions: `block`, `ask` and `allow` (monitor mode). See
  `docs/policy-format.md`.
- Three built-in policies from the TakaPay benchmark:
  `takapay-provenance`, `takapay-provenance-amount` and
  `takapay-provenance-consistent`.
- `GuardedTools` and `run_openai_loop`: a wrapper for OpenAI-compatible
  tool-calling loops (no `openai` dependency).
- `agent-provenance-mcp`: an MCP proxy that checks every `tools/call`
  between a client and a server and asks the user through MCP elicitation
  (both the 2025-11-25 and 2026-07-28 protocol versions). Install with
  the `mcp` extra.
- Decision messages in English and Bangla (`Decision.explain`,
  `Guard.explain`), with plain names for tools and arguments from a
  policy's `labels`. The Bangla text has not yet been reviewed by a
  native speaker.
- An example policy and scripted test cases for a second domain, an email
  agent (`examples/`).

### Checked

- The package gives the same decision as the benchmark's own defence code
  on all 883,989 candidate calls compared (`scripts/compare_with_benchmark.py`).
- Replaying every recorded benchmark run: with `takapay-provenance-amount`,
  0 attacks through and 0 correct payments blocked on the main set
  (`docs/replay.md`).
- Known limits, each with a test: `docs/limits.md`.
