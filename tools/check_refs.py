#!/usr/bin/env python3
"""Traceability check: reglament → specs → contract.

Checks:
1. every §N.M reference in the specs, the PRD and the contract points to an existing clause of
   the reglament edition in force;
2. every OpenSpec requirement references a reglament clause or an owner decision (D-NN);
3. every error code from ErrorCode in the contract is mapped to a reglament clause or marked as
   technical (the table in the ErrorCode description);
4. every error code mentioned in the specs exists in the contract, and vice versa — every
   non-technical contract code is covered by at least one scenario;
5. checks 1–2 also hold for the spec deltas of active changes in openspec/changes/;
6. every ErrorCode and every Window.status value of the contract has a row in design/state-map.md;
7. an open owner question «Q-NN (blocks `<change>`)» names an existing active change.

Run: python3 tools/check_refs.py  (standard library only)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.reglament import active_text, points  # noqa: E402

SPECS = sorted((ROOT / "openspec" / "specs").glob("*/spec.md"))
CHANGES = ROOT / "openspec" / "changes"
DELTAS = sorted(p for p in CHANGES.glob("*/specs/*/spec.md") if p.relative_to(CHANGES).parts[0] != "archive")
STATE_MAP = ROOT / "design" / "state-map.md"
CONTRACT = ROOT / "api" / "openapi.yaml"
PRD = ROOT / "docs" / "product" / "PRD.md"
DECISIONS = ROOT / "docs" / "product" / "owner-decisions.md"


def open_questions(decisions_text: str) -> dict[str, list[str]]:
    """Unanswered owner questions by the change they block. A struck-through question does not match."""
    out: dict[str, list[str]] = {}
    for q, change in re.findall(r"^- \*\*(Q-\d+) \(blocks `([^`]+)`\)", decisions_text, re.M):
        out.setdefault(change, []).append(q)
    return out


def requirement_errors(name: str, text: str, decisions: set[str]) -> list[str]:
    """Every requirement rests on a reglament clause or an existing owner decision."""
    errors = []
    text = re.sub(r"^## REMOVED Requirements\n.*?(?=^## |\Z)", "", text, flags=re.M | re.S)
    for block in re.split(r"^### Requirement: ", text, flags=re.M)[1:]:
        title, body = block.split("\n", 1)
        head = body.split("#### Scenario")[0]
        refs = re.findall(r"D-\d+", head)
        if not cited(head) and not refs:
            errors.append(f"{name}: requirement «{title}» has no reglament reference")
        errors += [f"{name}: «{title}» references a missing {d}" for d in refs if d not in decisions]
    return errors


def state_map_errors(contract: str, state_map: str, codes: list[str]) -> list[str]:
    """A contract state without a design row: the developer would have to improvise the screen."""
    errors = [f"design/state-map.md: no row for the error code {c}" for c in codes if f"`{c}`" not in state_map]
    window = re.search(r"^    Window:\n(?:(?:      .*)?\n)*?        status:\n(?:          .*\n)*?"
                       r"          enum: \[([^\]]+)\]", contract, re.M)
    if not window:
        return [*errors, "api/openapi.yaml: the Window.status enum was not found"]
    for value in re.split(r",\s*", window.group(1).strip()):
        if f"`Window.status = {value}`" not in state_map:
            errors.append(f"design/state-map.md: no row for `Window.status = {value}`")
    return errors


def cited(text: str) -> set[str]:
    out = set()
    for m in re.finditer(r"§\s?(\d+(?:\.\d+)?)(?:\s?[–-]\s?(\d+(?:\.\d+)?))?", text):
        a, b = m.group(1), m.group(2)
        out.add(a)
        if b and "." in a and "." in b and a.split(".")[0] == b.split(".")[0]:
            for i in range(int(a.split(".")[1]), int(b.split(".")[1]) + 1):
                out.add(f"{a.split('.')[0]}.{i}")
        elif b:
            out.add(b)
    return out


def main() -> int:
    reg_id, reg_text = active_text()
    valid = points(reg_text)
    decisions_text = DECISIONS.read_text(encoding="utf-8")
    decisions = set(re.findall(r"\|\s*(D-\d+)\s*\|", decisions_text)) | set(
        re.findall(r"^\s*-\s+\*\*(D-\d+)\.", decisions_text, re.M)
    )
    errors: list[str] = []

    contract = CONTRACT.read_text(encoding="utf-8")
    for path in [*SPECS, *DELTAS, PRD, CONTRACT]:
        for ref in sorted(cited(path.read_text(encoding="utf-8")) - valid):
            errors.append(f"{path.relative_to(ROOT)}: §{ref} is not in {reg_id}")

    spec_codes: set[str] = set()
    for spec in SPECS:
        text = spec.read_text(encoding="utf-8")
        spec_codes |= set(re.findall(r"`\d{3} ([A-Z_]+)`", text))
        errors += requirement_errors(str(spec.relative_to(ROOT)), text, decisions)
    for delta in DELTAS:
        # Codes are not compared here: the spec goes before the contract, a new code is not there yet.
        errors += requirement_errors(str(delta.relative_to(ROOT)), delta.read_text(encoding="utf-8"), decisions)
    for change, questions in open_questions(decisions_text).items():
        if change == "archive" or not (CHANGES / change).is_dir():
            errors.append(f"docs/product/owner-decisions.md: {', '.join(questions)} blocks a missing change {change}")

    enum = re.search(r"ErrorCode:\n(?:.*\n)*?\s+enum:\n((?:\s+- [A-Z_]+\n)+)", contract)
    codes = re.findall(r"- ([A-Z_]+)", enum.group(1)) if enum else []
    mapping = dict(re.findall(r"-\s+([A-Z_]+):\s*(.+)", contract))
    technical = {c for c, v in mapping.items() if v.strip() == "technical"}
    for code in codes:
        if code not in mapping:
            errors.append(f"api/openapi.yaml: code {code} is not mapped to a reglament clause")
        elif code not in technical and not cited(mapping[code]) and not re.search(r"D-\d+", mapping[code]):
            errors.append(f"api/openapi.yaml: code {code}: «{mapping[code]}» — no § reference")
    for code in sorted(spec_codes - set(codes)):
        errors.append(f"openspec: code {code} is in a scenario but not in the contract")
    for code in sorted(set(codes) - technical - spec_codes):
        errors.append(f"api/openapi.yaml: code {code} is not covered by any OpenSpec scenario")

    errors += state_map_errors(contract, STATE_MAP.read_text(encoding="utf-8"), codes)

    for e in errors:
        print("ERROR:", e)
    print(f"{reg_id}: clauses {len(valid)}; specs {len(SPECS)}; deltas {len(DELTAS)}; error codes {len(codes)}; "
          f"trace errors {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
