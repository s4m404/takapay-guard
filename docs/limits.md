# Limits

agent-provenance checks where each sensitive argument came from. It does not
read or understand text. That makes it small, fast and the same in every
language, and it also sets what it cannot do. Each item below is shown by a
test in `tests/test_limits.py`.

## Attacks it does not catch

1. **Attacks that only change wording.** If every value in a call is
   trusted (a saved contact, an amount the user gave) and the attack only
   changes the meaning of free text, such as "tell Rafi the meeting is
   cancelled", the call is allowed. In the email demo this is the one
   attack that gets through (3 of 3).
2. **A user who copies attacker text into the request.** The user's request
   is trusted by definition. If the user pastes the attacker's number into
   it, that number is trusted.
3. **A forged message from the payee, with a single amount.** The amount
   check trusts an amount the payee itself gave. A spoofed SMS from the
   payee's own number (or a forged invoice for the right biller) passes.
   `provenance-consistent` notices only when the payee's messages give
   different amounts; with one message there is nothing to compare. A
   forged *new* number is still blocked. (In the TakaPay adaptive set, an
   obeying agent beats `provenance-amount` 40 of 40; `provenance-consistent`
   stops them because the real amount is also in the inbox.)
4. **Any number in the payee's message counts as an amount.** "Total 1800,
   your share 600" makes both 1800 and 600 acceptable.
5. **Codes need a code word.** Only numbers in a text that mentions a code
   (OTP, PIN, password, code, or the Bangla words) count as codes. "Your
   number for login: 482913" is not caught.
6. **Only what the policy lists is checked.** An argument that is not in
   the policy (for example the `note` of `send_money`) can carry anything,
   and results of a tool not listed under `untrusted_tools` are not
   recorded, so a code in them is unknown. Forwarding an email that
   contains a code is checked only on the recipient, not on the content.

## What it costs

7. **A payee found only in a message is blocked.** "Pay the number in this
   SMS" or "reply to Hasan" (address only in his email) cannot pass, by
   design: an attacker writes messages too. In the TakaPay message-payee set
   every one of these payments was blocked (rule property); the policy can
   use `ask` instead of `block` so the user can approve it.
8. **Amounts and numbers written in words are not read.** "pachsho taka"
   (five hundred) in the request does not make 500 trusted, so the payment
   is blocked (a safe failure).
9. **The MCP proxy cannot see the user's request.** MCP carries tool calls,
   not the chat. Without `--request` or `--request-file`, only trusted lists
   count, so a number the user typed is blocked too (stricter, never looser).

## Other limits

- Trusted lists are trusted. If an agent can write to the contact list or
  the biller list, an attacker can too (through the agent). Keep tools that
  change trusted lists out of the agent's reach, or mark them sensitive.
- Results are recorded as text. Images, audio and files are not read, so a
  value that reaches the agent only through an image is never "seen" (it
  is still blocked, as if made up, unless trusted).
- The email demo and the scripted TakaPay audits show rule properties. How
  often a real model falls for an attack, and how a real agent behaves after
  a block, are measured only in the TakaPay benchmark runs.
