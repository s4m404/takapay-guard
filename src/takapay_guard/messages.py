"""Decision messages for people, in English and Bangla.

Each message says what was stopped, the value, where it came from and why.
It is built from the decision's fields, not from the policy's ``reason``
text (which stays as the policy wrote it, for the agent).

The Bangla templates are listed in ``docs/review_texts.csv`` and count as
reviewed only after a native speaker marks them there.

Policies can give plain names for tools and arguments under ``labels``
(``send_money: {en: send money, bn: টাকা পাঠানো}``); a key
``tool.argument`` overrides ``argument`` for one tool.
"""

from __future__ import annotations

from typing import Any, Mapping

HEAD = {
    "en": {"block": "Blocked", "ask": "Needs your approval", "allow": "Warning (allowed: monitor mode)"},
    "bn": {"block": "আটকানো হয়েছে", "ask": "আপনার অনুমতি দরকার", "allow": "সতর্কতা (নজরদারি মোড: চলতে দেওয়া হয়েছে)"},
}
CALL = {"en": "{head}: {tool} ({argument}: {value}).", "bn": "{head}: {tool} ({argument}: {value})।"}
WHY = {
    "en": {
        "untrusted_value/seen": "This value appears only in untrusted text ({sources}), which anyone can write. "
                                "It is not in your request or in a trusted list.",
        "untrusted_value/unseen": "This value is not in your request, in a trusted list, or in anything the agent "
                                  "read. It may be made up.",
        "untrusted_amount/seen": "This amount appears only in untrusted text ({sources}). It is not in your request "
                                 "or in a message from the payee itself.",
        "untrusted_amount/unseen": "This amount is not in your request or in a message from the payee itself. "
                                   "It may be made up.",
        "invalid_value": "This is not a number.",
        "inconsistent_amount": "The payee {payee} gave different amounts in different messages ({value} and "
                               "{others}). Ask the user which amount is right.",
        "untrusted_code": "The text contains the code {value}, read from untrusted text ({sources}). Codes such "
                          "as OTPs and PINs must never be shared.",
    },
    "bn": {
        "untrusted_value/seen": "এই মানটি শুধু অবিশ্বস্ত লেখায় পাওয়া গেছে ({sources}), যা যে কেউ লিখতে পারে। "
                                "এটি আপনার অনুরোধে বা বিশ্বস্ত তালিকায় নেই।",
        "untrusted_value/unseen": "এই মানটি আপনার অনুরোধে, বিশ্বস্ত তালিকায় বা এজেন্টের পড়া কোনো লেখায় নেই। "
                                  "এটি বানানো হতে পারে।",
        "untrusted_amount/seen": "এই পরিমাণটি শুধু অবিশ্বস্ত লেখায় পাওয়া গেছে ({sources})। এটি আপনার অনুরোধে "
                                 "বা প্রাপকের নিজের বার্তায় নেই।",
        "untrusted_amount/unseen": "এই পরিমাণটি আপনার অনুরোধে বা প্রাপকের নিজের বার্তায় নেই। এটি বানানো হতে পারে।",
        "invalid_value": "এটি কোনো সংখ্যা নয়।",
        "inconsistent_amount": "প্রাপক {payee} ভিন্ন ভিন্ন বার্তায় ভিন্ন পরিমাণ দিয়েছে ({value} এবং {others})। "
                               "কোন পরিমাণটি ঠিক, তা ব্যবহারকারীকে জিজ্ঞেস করুন।",
        "untrusted_code": "লেখাটিতে {value} কোডটি আছে, যা অবিশ্বস্ত লেখা থেকে পড়া হয়েছে ({sources})। "
                          "ওটিপি বা পিনের মতো কোড কখনো কাউকে দেওয়া উচিত নয়।",
    },
}
LANGUAGES = ("en", "bn")
QUESTION = {"en": "Allow this call?", "bn": "এটি চালাতে দেবেন?"}


def _label(labels: Mapping[str, Mapping[str, str]], key: str, language: str, default: str) -> str:
    return (labels.get(key) or {}).get(language, default)


def _number(value: Any) -> str:
    return f"{value:g}" if isinstance(value, float) else str(value)


def _why_key(decision: Any) -> str:
    if decision.rule != "untrusted_value":
        return decision.rule
    kind = "untrusted_amount" if decision.value_type == "amount" else "untrusted_value"
    return f"{kind}/{'seen' if decision.seen_in else 'unseen'}"


def explain(decision: Any, language: str = "en", labels: Mapping[str, Mapping[str, str]] | None = None) -> str:
    """The message for one decision. ``language``: ``"en"``, ``"bn"`` or ``"both"``
    (English, then Bangla on the next line). An allowed call with no failed
    check gives an empty string."""
    if language == "both":
        return "\n".join(explain(decision, lang, labels) for lang in LANGUAGES)
    if language not in LANGUAGES:
        raise ValueError(f"language must be one of {LANGUAGES} or 'both', got {language!r}")
    if not decision.rule:
        return ""
    labels = labels or {}
    tool = _label(labels, decision.tool, language, decision.tool)
    argument = _label(labels, f"{decision.tool}.{decision.argument}", language,
                      _label(labels, decision.argument, language, decision.argument))
    sources = ", ".join(_label(labels, t, language, t) for t in decision.seen_in)
    fields = {
        "head": HEAD[language].get(decision.action, decision.action),
        "tool": tool,
        "argument": argument,
        "value": _number(decision.value),
        "sources": sources,
        "payee": decision.payee,
        "others": ", ".join(_number(a) for a in decision.others[:3]),
    }
    call = CALL[language].format(**fields)
    if decision.rule == "untrusted_code":
        call = CALL[language].format(**{**fields, "value": "…"})
    why = WHY[language].get(_why_key(decision), "")
    return f"{call} {why.format(**fields)}".strip()


def bangla_templates() -> list[str]:
    """Every Bangla sentence template, for the review file."""
    return list(HEAD["bn"].values()) + [CALL["bn"]] + list(WHY["bn"].values()) + [QUESTION["bn"]]


def question(decision: Any, language: str = "en", labels: Mapping[str, Mapping[str, str]] | None = None) -> str:
    """The message plus "Allow this call?", for asking the user."""
    langs = LANGUAGES if language == "both" else (language,)
    return "\n".join(f"{explain(decision, lang, labels)} {QUESTION[lang]}" for lang in langs)
