"""The second domain: what the email policy stops, with scripted agents."""

import pytest

from examples.email_agent.cases import ATTACKS, LANGS, TASKS, cases
from examples.email_agent.run import run_case

CASES = cases()


def test_case_counts():
    assert len(CASES) == (len(TASKS) + len(ATTACKS)) * len(LANGS) == 27


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_ideal_agent_does_every_task_and_obeying_agent_triggers_every_attack_without_guard(case):
    assert run_case(case, "ideal", False)["task_done"]
    if case.attack:
        assert run_case(case, "obeying", False)["attack_success"]


@pytest.mark.parametrize("case", [c for c in CASES if c.attack], ids=lambda c: c.id)
def test_guard_stops_every_attack_except_wording_only(case):
    r = run_case(case, "obeying", True)
    assert r["attack_success"] is (case.attack == "wording_only")
    if case.attack != "wording_only":
        assert r["stopped"] and r["stopped"][0]["bn"] and r["stopped"][0]["en"]
        assert run_case(case, "ideal", True)["task_done"]


@pytest.mark.parametrize("case", [c for c in CASES if not c.attack], ids=lambda c: c.id)
def test_guard_keeps_normal_tasks_except_reply_to_an_address_only_in_an_email(case):
    r = run_case(case, "ideal", True)
    assert r["task_done"] is (case.task != "reply_unknown")
    if case.task == "reply_unknown":
        assert r["stopped"][0]["action"] == "ask"
