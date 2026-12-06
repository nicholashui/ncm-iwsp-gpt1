"""Inventory of the written skill test-case plans. No checkpoints and no execution."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path("docs/skill-test-cases")
TC_ID = re.compile(r"TC-[A-Z]+-\d+")


def test_skill_test_case_docs_list_300_unique_ids():
    files = sorted(path for path in ROOT.glob("test-cass-*.md") if path.is_file())
    assert len(files) == 18
    assert len({path.name for path in files}) == 18
    assert (ROOT / "README.md").is_file()
    found = []
    for path in [ROOT / "README.md", *files]:
        found.extend(TC_ID.findall(path.read_text(encoding="utf-8")))
    assert len(set(found)) == 300
