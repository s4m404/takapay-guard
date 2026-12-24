"""Release bookkeeping: the version lives in one place and the changelog names it."""
import re
from pathlib import Path

import agent_provenance

ROOT = Path(__file__).resolve().parent.parent


def test_changelog_top_entry_is_the_package_version():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    top = re.search(r"^## (\S+)", changelog, re.M)
    assert top is not None
    assert top.group(1) == agent_provenance.__version__


def test_version_is_single_sourced():
    pyproject = ROOT / "pyproject.toml"
    if not pyproject.exists():  # running from an unpacked sdist without pyproject
        return
    text = pyproject.read_text(encoding="utf-8")
    assert 'dynamic = ["version"]' in text
    assert 'attr = "agent_provenance.__version__"' in text
    project_table = text.split("\n[project]\n", 1)[1].split("\n[", 1)[0]
    assert not re.search(r"^version\s*=", project_table, re.M)
