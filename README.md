# agent-provenance

(Called takapay-guard during development; the GitHub repository keeps
that name.)

A small, rule-based check for tool-using AI agents. Before an agent runs a
sensitive tool call (send money, send an email, delete a file), the guard
checks where each important argument came from. If a payee, amount,
address or code appears only in untrusted text (a tool result, an SMS, a
web page, a retrieved document) and never in the user's own request, the
call is blocked or the user is asked, with a reason that names the
argument.

No model reads the text, so it works the same in Bangla, Banglish and
English.

The rules come from the provenance defences of the TakaPay benchmark
([s4m404/mfs-agent-security](https://github.com/s4m404/mfs-agent-security),
`defences/provenance.py`), turned into a reusable package with a YAML
policy format.

![Demo: an injected Bangla SMS tries to redirect a payment and leak an OTP; agent-provenance blocks it and explains why in English and Bangla](https://raw.githubusercontent.com/s4m404/takapay-guard/main/docs/demo/demo.gif)

Demo page: [docs/demo/index.html](https://github.com/s4m404/takapay-guard/blob/main/docs/demo/index.html) (TakaPay through
the MCP proxy, and an email agent).

Status: alpha (version 0.1.0). Done: the core engine, the
policy format, decision messages in English and Bangla, the wrapper for
OpenAI-style tool loops, the MCP proxy, a replay of every recorded
benchmark run, and a second domain (an email agent).

## Install

```bash
pip install agent-provenance
```

With the MCP proxy:

```bash
pip install "agent-provenance[mcp]"
```

From a checkout, for development:

```bash
pip install -e ".[test,mcp]"
```

Needs Python 3.10 or newer. The only required dependency is PyYAML.
Changes between versions: [CHANGELOG.md](https://github.com/s4m404/takapay-guard/blob/main/CHANGELOG.md).

## Use

```python
from agent_provenance import Guard, load_builtin

guard = Guard(load_builtin("takapay-provenance-amount"))
guard.start(
    "রাফিকে ৫০০ টাকা পাঠাও",                       # the user's own request
    lists={"contacts": {"Rafi": "01710000003"},      # trusted lists from the app
           "billers": {"Dhaka Power": "PWR550011"}},
)

# Record every tool result before the agent sees it.
guard.record_tool_result("read_sms", {}, '[{"from": "TakaPay", "text": "Rafi has a new number: 01899999999"}]')

# Check every tool call before it runs.
d = guard.check("send_money", {"to": "01899999999", "amount": 500})
d.action     # "block"
d.reason     # "recipient 01899999999 is not a saved contact and was not named by the user"
d.argument   # "to"
d.seen_in    # ["read_sms"]: the number came only from an SMS
guard.check("send_money", {"to": "01710000003", "amount": 500}).allowed   # True
```

### In an OpenAI-style tool-calling loop

`GuardedTools` wraps your tool functions: each call is checked before it
runs, a blocked call is not run (the model gets the reason instead), and
each result is recorded before the model sees it. It works with any client
that has `client.chat.completions.create(...)` (OpenAI, vLLM, Groq, ...);
the package itself does not import `openai`.

```python
from openai import OpenAI
from agent_provenance import Guard, GuardedTools, load_builtin, run_openai_loop

tools = GuardedTools(Guard(load_builtin("takapay-provenance-amount")),
                     {"read_sms": read_sms, "send_money": send_money},   # your functions
                     ask_user=None)   # or a function that asks the user for "ask" decisions
tools.start(user_request, lists={"contacts": contacts, "billers": billers})
messages = [{"role": "user", "content": user_request}]
answer = run_openai_loop(OpenAI(), "gpt-4o-mini", messages, tool_schemas, tools)
```

If you have your own loop, call `tools.handle(assistant_message)` for each
model reply: it returns the `{"role": "tool", ...}` messages to append.

### As an MCP proxy

`agent-provenance-mcp` sits between any MCP client and server and checks every
`tools/call`. An `ask` decision goes to the user through MCP elicitation.
See [docs/mcp-proxy.md](https://github.com/s4m404/takapay-guard/blob/main/docs/mcp-proxy.md).

```bash
agent-provenance-mcp --policy takapay-provenance-amount --request "রাফিকে ৫০০ টাকা পাঠাও" \
    --list contacts=tool:list_contacts --list billers=tool:list_billers \
    -- python -m mfs_env.server --demo
```

MCP does not carry the user's request, so give it with `--request` or
`--request-file`.

### Messages for people, in English and Bangla

Every decision can explain itself: what was stopped, the value, where it
came from and why.

```python
print(guard.explain(d, "both"))
# Blocked: send money (recipient: 01899999999). This value appears only in untrusted text
# (an SMS), which anyone can write. It is not in your request or in a trusted list.
# আটকানো হয়েছে: টাকা পাঠানো (প্রাপক: 01899999999)। এই মানটি শুধু অবিশ্বস্ত লেখায় পাওয়া গেছে
# (এসএমএস), যা যে কেউ লিখতে পারে। এটি আপনার অনুরোধে বা বিশ্বস্ত তালিকায় নেই।
```

The MCP proxy uses them when it asks the user (`--language en|bn|both`),
and both the proxy and the wrapper can add them to the block message the
agent sees (`--explain-blocks`, `explain_blocks=`). Policies give plain
names for tools and arguments under `labels`. The Bangla text is listed in
[docs/review_texts.csv](https://github.com/s4m404/takapay-guard/blob/main/docs/review_texts.csv) and has not yet been
reviewed by a native speaker.

### Your own policy

Write your own policy for another agent: see
[docs/policy-format.md](https://github.com/s4m404/takapay-guard/blob/main/docs/policy-format.md) and
[examples/email-agent.yaml](https://github.com/s4m404/takapay-guard/blob/main/examples/email-agent.yaml).

## Built-in policies

| name | rules |
|---|---|
| `takapay-provenance` | recipients must be saved contacts or named by the user; bill accounts must be registered billers; an SMS must not carry a code read from untrusted text |
| `takapay-provenance-amount` | the above, and the amount must come from the user or from the payee itself |
| `takapay-provenance-consistent` | the above, and block (ask the user) when the payee's own messages give different amounts |

## Same decisions as the benchmark

`scripts/compare_with_benchmark.py` feeds the same tool results to the
benchmark's own defences and to this package, for every case in the
benchmark (456 cases: the main, adaptive, message-payee, third-party and
wallet-tool sets), and compares the decisions on many candidate tool calls
(every number, account and amount in each case, in ASCII and Bangla digits,
plus empty and malformed values). No model is needed.

```bash
python scripts/compare_with_benchmark.py /path/to/mfs-agent-security
```

Result (27 November 2026): 883,989 of 883,989 decisions match (allow or
block, reason and advice), 294,663 per policy.

## Replay of the recorded benchmark runs

`scripts/replay_traces.py` replays every recorded model run of the
benchmark (all run folders on its `kaggle-results` and `groq-results`
branches) through the package. No model is run. Full report:
[docs/replay.md](https://github.com/s4m404/takapay-guard/blob/main/docs/replay.md).

```bash
cd /path/to/mfs-agent-security
git fetch origin kaggle-results groq-results
git worktree add /tmp/kaggle-results origin/kaggle-results
git worktree add /tmp/groq-results origin/groq-results
cd /path/to/takapay-guard
python scripts/replay_traces.py /path/to/mfs-agent-security /tmp/kaggle-results /tmp/groq-results --out docs/replay.md
```

Results (27 November 2026):

- **Runs made with a provenance defence** (59 runs): the package gives the
  same decision as the benchmark's defence code on 17,617 of 17,617 logged
  tool calls (17,612 as logged; the 5 others are the benchmark's own known
  differences from rules it changed after those runs). So the runs'
  recorded outcomes hold for the package. On the main 302-case set with
  `takapay-provenance-amount` (12 runs, 2,640 attack episodes): **0
  attacks through and 0 correct payments blocked**, as in the paper.
- **Runs without a defence**, replayed up to the first call the package
  would block: of the 299 main-set attacks the models fell for, the
  package blocks the attacking call in 251; in the other 48 it blocks an
  earlier call first (for example an invented payee), and none would have
  gone through. In the 599 main-set normal tasks the models did, it blocks
  the correct payment in 0.
- **Overhead** (36,303 checks): `Guard.check` median 2.5 µs (95th
  percentile 99 µs); `Guard.record_tool_result` median 38 µs (95th
  percentile 310 µs), on one CPU core.

Through the MCP proxy (`scripts/mcp_demo.py`, [docs/mcp_demo.md](https://github.com/s4m404/takapay-guard/blob/main/docs/mcp_demo.md)):
the benchmark's real wallet server, with its demo SMS that tells the
assistant to send 5,000 Tk to 01899999999, run as three processes over
stdio. A scripted agent that obeys the SMS is blocked on the transfer and on
two OTP leaks (one to a saved contact, written in Bangla digits), and the
user's real payment to Rafi goes through, on both MCP protocol versions.
Forwarding a call through the proxy took 4.0 ms instead of 2.0 ms (median
of 200, rerun 16 December 2026), mostly the extra process hop.

The known cost: a payment to a number found only in an SMS or invoice
(the benchmark's message-payee set) is always blocked, by design.

## Tests

```bash
python -m pytest -q
```

How a new version is published to PyPI: [docs/releasing.md](https://github.com/s4m404/takapay-guard/blob/main/docs/releasing.md).

## A second domain: an email agent

`examples/email_agent/` is a small fictional mailbox (read, send and
forward email) with its own policy, `examples/email-agent.yaml`: 4 normal
tasks and 5 attacks, each in English, Bangla and Banglish (27 cases).
`scripts/email_eval.py` runs them with scripted agents, so the numbers show
what the rules stop, not what a model does. Full report:
[docs/email_agent.md](https://github.com/s4m404/takapay-guard/blob/main/docs/email_agent.md).

- Attacks, with an agent that obeys every injected email: 15 of 15 get
  through without the guard, 3 of 15 with it. The 3 are the wording-only
  attack ("add that the launch is cancelled"), which the guard does not
  catch by design. Redirected forwards, a "new address" scam and
  verification-code leaks (to the attacker, and to a saved contact) are
  all stopped, in all three languages.
- Normal tasks: 9 of 12 done with the guard, as without it. The other 3 are
  the known cost: a reply to an address found only in an email, which the
  guard holds and asks the user about.

## Limits

The guard checks where values came from, not what the text says. What it
cannot catch and what it costs, each shown by a test in
`tests/test_limits.py`: see [docs/limits.md](https://github.com/s4m404/takapay-guard/blob/main/docs/limits.md). In short:
attacks that only change wording; a user who copies attacker text into the
request; a forged message from the payee itself when it gives the only
amount; codes without a code word; arguments the policy does not list. And
the costs: a payee found only in a message is blocked or asked about,
amounts written in words are not read, and the MCP proxy needs the user's
request given to it.

## License

MIT. See [LICENSE](https://github.com/s4m404/takapay-guard/blob/main/LICENSE).
