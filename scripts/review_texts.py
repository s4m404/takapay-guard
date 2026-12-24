"""Write docs/review_texts.csv: every Bangla sentence in the package, for
native-speaker review. Keeps the reviewer's answers (column `natural`, Y or
N, and `notes`) for sentences whose text did not change; new sentences are
added at the end with `natural` empty (needs review). Row ids never change;
a sentence no longer used stays, marked "(no longer used)".

    python scripts/review_texts.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from agent_provenance import builtin_policies, load_builtin, load_policy  # noqa: E402
from agent_provenance.messages import bangla_templates  # noqa: E402

CSV = ROOT / "docs" / "review_texts.csv"
FIELDS = ["id", "where", "text", "natural", "notes"]


def current() -> list[tuple[str, str]]:
    """(where, text) for every Bangla sentence, in a stable order."""
    rows = [("messages.py", t) for t in bangla_templates()]
    for name in builtin_policies():
        for key, label in load_builtin(name).labels.items():
            if "bn" in label:
                rows.append((f"policy labels: {key}", label["bn"]))
    for path in sorted((ROOT / "examples").glob("*.yaml")):
        for key, label in load_policy(path).labels.items():
            if "bn" in label:
                rows.append((f"examples/{path.name} labels: {key}", label["bn"]))
    try:
        from examples.email_agent.cases import bangla_texts
    except ImportError:
        bangla_texts = None
    if bangla_texts:
        rows += [("examples/email_agent", t) for t in bangla_texts()]
    seen, out = set(), []
    for where, text in rows:
        if text not in seen:
            seen.add(text)
            out.append((where, text))
    return out


def main() -> None:
    old = list(csv.DictReader(open(CSV, encoding="utf-8"))) if CSV.exists() else []
    now = dict((t, w) for w, t in current())
    rows = []
    for r in old:
        r["where"] = now.get(r["text"], "(no longer used)")
        rows.append(r)
    known = {r["text"] for r in old}
    for where, text in current():
        if text not in known:
            rows.append({"id": str(len(rows) + 1), "where": where, "text": text, "natural": "", "notes": ""})
    with open(CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{CSV.relative_to(ROOT)}: {len(rows)} sentences, {sum(not r['natural'] and r['where'] != '(no longer used)' for r in rows)} need review")


if __name__ == "__main__":
    main()
