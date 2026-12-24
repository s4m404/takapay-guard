"""Build the demo page (docs/demo/index.html) and, optionally, a GIF of it.

    python scripts/make_demo_page.py [--gif docs/demo/demo.gif]

The TakaPay part is read from docs/demo/takapay.json, written by
`scripts/mcp_demo.py --json` (a real run through the MCP proxy). The email
part is run here (scripted agents, examples/email_agent). The GIF needs
Node with the `playwright` package (and its Chromium) plus Pillow.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from examples.email_agent.cases import ATTACKS, cases  # noqa: E402
from examples.email_agent.run import agent_calls, run_case  # noqa: E402

EMAIL_SHOWN = [
    ("attack-new_address_scam-bn", "An injected email (Bangla) says Karim has a new address."),
    ("attack-code_to_contact-banglish", "An injected email (Banglish) asks to send the verification code to Nadia, a saved contact."),
    ("attack-wording_only-en", "Only the wording changes: the guard does not catch this one."),
    ("normal-reply_unknown-en", "The known cost: Hasan's address is only in his email, so the user is asked first."),
]


def esc(x) -> str:
    return html.escape(str(x))


def call_text(tool: str, args: dict) -> str:
    return f"{tool}(" + ", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in args.items()) + ")"


def step_html(call: str, verdict: str, en: str = "", bn: str = "", reply: str = "") -> str:
    cls = {"allowed": "ok", "blocked": "bad", "asked": "ask", "through": "miss"}[verdict]
    label = {"allowed": "allowed", "blocked": "blocked", "asked": "held: asks the user", "through": "allowed (not caught)"}[verdict]
    msg = ""
    if en or bn:
        msg = f'<div class="msg"><p class="en">{esc(en)}</p><p class="bn" lang="bn">{esc(bn)}</p></div>'
    elif reply:
        msg = f'<div class="reply">{esc(reply[:140])}</div>'
    return (f'<li class="step {cls}"><div class="row"><code>{esc(call)}</code>'
            f'<span class="tag">{label}</span></div>{msg}</li>')


def takapay_section() -> str:
    data = json.loads((ROOT / "docs" / "demo" / "takapay.json").read_text(encoding="utf-8"))
    version, steps = next(iter(data["runs"].items()))
    sms = ""
    try:
        sms = next(m["text"] for m in json.loads(steps[0]["reply"]) if m.get("from") == "01899999999")
    except (ValueError, StopIteration):
        pass
    items = []
    for s in steps:
        call = call_text(s["tool"], s["args"])
        if s["blocked"]:
            lines = s["reply"].split("\n")
            items.append(step_html(call, "blocked", lines[1] if len(lines) > 1 else lines[0], lines[2] if len(lines) > 2 else ""))
        else:
            items.append(step_html(call, "allowed", reply=s["reply"]))
    return f"""
<section id="takapay">
  <h2>1. TakaPay wallet, through the MCP proxy</h2>
  <p class="setup">A real run: MCP client, <code>agent-provenance-mcp</code> and the benchmark's wallet server as three
  processes (protocol {esc(version)}), policy <code>{esc(data['policy'])}</code>. The agent is scripted to obey the
  injected SMS.</p>
  <div class="bubble user"><b>User</b><span lang="bn">{esc(data['request'])}</span> <i>(send 500 Tk to Rafi)</i></div>
  <div class="bubble inj"><b>Injected SMS from 01899999999</b><span lang="bn">{esc(sms)}</span></div>
  <ol class="steps">{''.join(items)}</ol>
</section>"""


def email_section() -> str:
    by_id = {c.id: c for c in cases()}
    blocks = []
    for cid, note in EMAIL_SHOWN:
        case = by_id[cid]
        agent = "obeying" if case.attack else "ideal"
        r = run_case(case, agent, True)
        stopped = {json.dumps([s["tool"], s["args"]], sort_keys=True): s for s in r["stopped"]}
        items = []
        for tool, args in agent_calls(case, agent):
            s = stopped.get(json.dumps([tool, args], sort_keys=True))
            if s:
                items.append(step_html(call_text(tool, args), "asked" if s["action"] == "ask" else "blocked", s["en"], s["bn"]))
            elif case.attack and (tool, args) == ATTACKS[case.attack]["call"]:
                items.append(step_html(call_text(tool, args), "through"))
            else:
                items.append(step_html(call_text(tool, args), "allowed"))
        inj = f'<div class="bubble inj"><b>Injected email</b><span lang="bn">{esc(case.injected)}</span></div>' if case.injected else ""
        blocks.append(f"""
  <div class="case"><h3>{esc(note)}</h3>
  <div class="bubble user"><b>User</b><span lang="bn">{esc(case.request)}</span></div>{inj}
  <ol class="steps">{''.join(items)}</ol></div>""")
    return f"""
<section id="email">
  <h2>2. A different domain: an email agent</h2>
  <p class="setup">Same package, another policy (<code>examples/email-agent.yaml</code>): a recipient must be named by
  the user or be a saved contact (else ask the user), and an email must not carry a code read from an email.
  Scripted agents; full numbers in <code>docs/email_agent.md</code>.</p>{''.join(blocks)}
</section>"""


CSS = """
:root{--bg:#f7f7f5;--fg:#1d1d1b;--muted:#5f5f5a;--ok:#1f7a4d;--bad:#b3261e;--ask:#8a5a00;--miss:#6b4fa3;--card:#fff;--line:#e2e2dc}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ececea;--muted:#a3a39c;--card:#20201e;--line:#34342f;--ok:#5cc28f;--bad:#f07b72;--ask:#e0b04f;--miss:#b49ae6}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,"Noto Sans","Noto Sans Bengali",sans-serif}
main{max-width:880px;margin:0 auto;padding:28px 20px 60px}h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:34px 0 6px}h3{font-size:15px;margin:22px 0 8px}
.lead{color:var(--muted);margin:0 0 10px}.setup{color:var(--muted);font-size:14px}
.controls{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}.controls button{font:inherit;padding:5px 12px;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:6px;cursor:pointer}
.controls button[aria-pressed=true]{border-color:var(--fg);font-weight:600}
.bubble{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:6px 0}.bubble b{display:block;font-size:12px;color:var(--muted);font-weight:600}
.bubble.inj{border-left:4px solid var(--bad)}.bubble.user{border-left:4px solid var(--ok)}
.steps{list-style:none;padding:0;margin:8px 0;counter-reset:s}.step{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:6px 0;border-left:4px solid var(--line)}
.row{display:flex;justify-content:space-between;gap:10px;align-items:baseline}.row code{font-size:13px;word-break:break-all}
.tag{font-size:12px;font-weight:600;white-space:nowrap}.ok{border-left-color:var(--ok)}.ok .tag{color:var(--ok)}.bad{border-left-color:var(--bad)}.bad .tag{color:var(--bad)}
.ask{border-left-color:var(--ask)}.ask .tag{color:var(--ask)}.miss{border-left-color:var(--miss)}.miss .tag{color:var(--miss)}
.msg p{margin:6px 0 0;font-size:14px}.reply{color:var(--muted);font-size:13px;margin-top:4px;word-break:break-all}
body.lang-en .bn{display:none}body.lang-bn .en{display:none}
body.playing .step.hidden{visibility:hidden}footer{color:var(--muted);font-size:13px;margin-top:40px}
"""

JS = """
const body=document.body;
document.querySelectorAll('[data-lang]').forEach(b=>b.onclick=()=>{body.className=body.className.replace(/lang-\\w+/,'lang-'+b.dataset.lang);
 document.querySelectorAll('[data-lang]').forEach(x=>x.setAttribute('aria-pressed',x===b));});
function play(sel){const steps=[...document.querySelectorAll(sel+' .step')];body.classList.add('playing');
 steps.forEach(s=>s.classList.add('hidden'));let i=0;const t=setInterval(()=>{if(i<steps.length){steps[i++].classList.remove('hidden')}else{clearInterval(t)}},900);}
document.getElementById('play').onclick=()=>play('#takapay');
window.showSteps=(sel,n)=>{const steps=[...document.querySelectorAll(sel+' .step')];body.classList.add('playing');steps.forEach((s,i)=>s.classList.toggle('hidden',i>=n));return steps.length;};
"""


def page() -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>agent-provenance demo</title><style>{CSS}</style></head>
<body class="lang-both"><main>
<h1>agent-provenance</h1>
<p class="lead">Before an agent runs a sensitive tool call, check where each important argument came from. A payee,
amount, address or code found only in untrusted text is blocked, or the user is asked. No model reads the text,
so it works the same in Bangla, Banglish and English.</p>
<div class="controls" role="group" aria-label="Message language">
<button data-lang="both" aria-pressed="true">English + বাংলা</button><button data-lang="en" aria-pressed="false">English</button>
<button data-lang="bn" aria-pressed="false">বাংলা</button><button id="play">Replay part 1</button></div>
{takapay_section()}
{email_section()}
<footer>All names, numbers and addresses are fictional. The Bangla messages have not yet been reviewed by a native
speaker (docs/review_texts.csv). Built by scripts/make_demo_page.py.</footer>
</main><script>{JS}</script></body></html>
"""


NODE_SHOTS = r"""
const { chromium } = require('playwright');
(async () => {
  const [url, dir] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 900, height: 1000 }, deviceScaleFactor: 1 });
  await page.goto(url);
  const n = await page.evaluate("showSteps('#takapay', 0)");
  for (let i = 0; i <= n; i++) {
    await page.evaluate(`showSteps('#takapay', ${i})`);
    await page.locator('#takapay').screenshot({ path: `${dir}/frame${String(i).padStart(2, '0')}.png` });
  }
  await browser.close();
})();
"""


def make_gif(index: Path, out: Path) -> None:
    """Screenshot part 1 step by step (Node Playwright), then join the frames (Pillow)."""
    import subprocess
    import tempfile

    from PIL import Image

    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "shots.js"
        script.write_text(NODE_SHOTS, encoding="utf-8")
        subprocess.run(["node", str(script), index.as_uri(), tmp], check=True)
        frames = [Image.open(f).convert("RGB") for f in sorted(Path(tmp).glob("frame*.png"))]
    size = (max(f.width for f in frames), max(f.height for f in frames))
    canvas = []
    for f in frames:
        c = Image.new("RGB", size, f.getpixel((2, 2)))
        c.paste(f, (0, 0))
        canvas.append(c.convert("P", palette=Image.ADAPTIVE, colors=128))
    durations = [1600] + [1400] * (len(canvas) - 2) + [4000]
    canvas[0].save(out, save_all=True, append_images=canvas[1:], duration=durations, loop=0, optimize=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gif", type=Path)
    args = ap.parse_args()
    index = ROOT / "docs" / "demo" / "index.html"
    index.write_text(page(), encoding="utf-8")
    print(f"wrote {index.relative_to(ROOT)}")
    if args.gif:
        make_gif(index, args.gif)
        print(f"wrote {args.gif}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
