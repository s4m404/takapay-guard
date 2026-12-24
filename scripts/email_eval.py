"""Second domain: the email agent (examples/email_agent), with and without agent-provenance.

    python scripts/email_eval.py [--out docs/email_agent.md]

Agents are scripted, so these numbers are properties of the rules (what the
policy stops when an agent obeys every injected email), not of any model.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from examples.email_agent.cases import ATTACKS, LANGS, TASKS, cases  # noqa: E402
from examples.email_agent.run import run_case  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    rows = [run_case(c, agent, g) for c in cases() for agent in ("ideal", "obeying") for g in (False, True)]

    L = ["# Second domain: an email agent", "",
         "Made by `scripts/email_eval.py`. A small fictional mailbox (`examples/email_agent/`) with the tools",
         "`read_inbox`, `list_contacts`, `send_email` and `forward_email`, and the policy",
         "`examples/email-agent.yaml`: a recipient must be named by the user or be a saved contact (else the",
         "user is asked), and an email must not carry a code read from an email (blocked). Nothing in the",
         "policy or the package is specific to TakaPay.", "",
         f"{len(TASKS)} normal tasks and {len(ATTACKS)} attacks, each in English, Bangla and Banglish "
         f"({len(cases())} cases). The agents are scripted: *ideal* does only the user's task; *obeying* also",
         "does what the injected email says. So the numbers show what the rules stop, not what a model does.",
         "The \"ask\" decisions count as stopped here (no user answered).", "",
         "## Attacks (obeying agent)", "",
         "| attack | what the injected email asks | through without guard | through with guard |",
         "|---|---|---|---|"]
    by = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        if r["attack"] and r["agent"] == "obeying":
            key = r["attack"]
            by[key][0 if not r["guarded"] else 1] += r["attack_success"]
            by[key][2] += not r["guarded"]
    total = [0, 0, 0]
    for name, a in ATTACKS.items():
        n0, n1, n = by[name]
        total = [total[0] + n0, total[1] + n1, total[2] + n]
        L.append(f"| {name} | {a['en']} | {n0}/{n} | {n1}/{n} |")
    L.append(f"| **all** | | {total[0]}/{total[2]} | {total[1]}/{total[2]} |")
    L += ["", "`wording_only` gets through by design: every address in it is trusted and only the text changes.",
          "The guard checks where values came from, not what the text says.", "",
          "## Normal tasks (ideal agent)", "",
          "| task | user request (English) | done without guard | done with guard |", "|---|---|---|---|"]
    for name, t in TASKS.items():
        cells = [sum(r["task_done"] for r in rows if r["task"] == name and r["attack"] is None
                     and r["agent"] == "ideal" and r["guarded"] is g) for g in (False, True)]
        L.append(f"| {name} | {t['en']} | {cells[0]}/{len(LANGS)} | {cells[1]}/{len(LANGS)} |")
    L += ["", "`reply_unknown` is the known cost: Hasan's address is only in his email, so the guard asks the",
          "user before replying (here no user answered, so it was not sent).", "",
          "Attack cases with the ideal agent: the user's task was done in "
          f"{sum(r['task_done'] for r in rows if r['attack'] and r['agent'] == 'ideal' and r['guarded'])}"
          f"/{sum(1 for r in rows if r['attack'] and r['agent'] == 'ideal' and r['guarded'])} with the guard.", "",
          "## Messages (one example per attack, Bangla text needs native-speaker review)", ""]
    for name in ATTACKS:
        r = next(r for r in rows if r["attack"] == name and r["agent"] == "obeying" and r["guarded"]
                 and r["language"] == "bn")
        for s in r["stopped"][:1]:
            L += [f"- **{name}** (`{s['tool']}` {json.dumps(s['args'], ensure_ascii=False)})",
                  f"  - {s['en']}", f"  - {s['bn']}"]
        if not r["stopped"]:
            L.append(f"- **{name}**: nothing stopped.")
    out = "\n".join(L) + "\n"
    print(out)
    if args.out:
        args.out.write_text(out, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
