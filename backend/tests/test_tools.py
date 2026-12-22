"""The repository teaches "test first" — so the tools in tools/ are checked by pytest too."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import check_refs  # noqa: E402
from tools.ai import context as ai_context  # noqa: E402
from tools.ai import llm_step, pr_checks  # noqa: E402
from tools.support.retrieve import Retriever  # noqa: E402


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, check=False)


# ---- reglament, traceability and documentation -------------------------------------------


def test_reglament__edition_in_force_by_metadata():
    from tools.reglament import active_text

    name, text = active_text()
    assert name == "REG-QUEUE-2"  # not REG-QUEUE-3: that one is a draft
    assert "status: active" in text


def test_check_refs__repository_is_clean():
    proc = run(str(ROOT / "tools" / "check_refs.py"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "trace errors 0" in proc.stdout


def test_docs_check__repository_is_clean(tmp_path):
    out = tmp_path / "docs_check.md"
    proc = run(str(ROOT / "tools" / "ai" / "docs_check.py"), "--out", str(out))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "No discrepancies found" in out.read_text(encoding="utf-8")


# ---- search over the reglament --------------------------------------------------------------


def test_retrieve__finds_the_clause_about_the_threshold():
    result = Retriever().search("how many hours before the start of the booking", k=3)
    assert not result.refused
    assert result.hits[0].chunk.cid == "REG-QUEUE-2 §3.4"


def test_retrieve__refuses_without_a_source():
    result = Retriever().search("what is the weather on Mars", k=3)
    assert result.refused


# ---- model answer validator ---------------------------------------------------------------

SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["ok", "changes_requested"]},
        "n": {"type": "integer"},
    },
    "required": ["verdict"],
    "additionalProperties": False,
}


def test_validate__valid_answer():
    assert llm_step.validate({"verdict": "ok", "n": 1}, SCHEMA) == []


def test_validate__unexpected_field_and_value_outside_enum():
    errors = llm_step.validate({"verdict": "maybe", "extra": 1}, SCHEMA)
    assert any("extra" in e for e in errors)
    assert any("is not from" in e for e in errors)


def test_validate__bool_is_not_a_number():
    errors = llm_step.validate({"verdict": "ok", "n": True}, SCHEMA)
    assert any("integer" in e for e in errors)


def test_validate__unknown_keyword_is_an_error():
    with pytest.raises(ValueError, match="pattern"):
        llm_step.validate("abc", {"type": "string", "pattern": "^a"})


def test_context__reg_points_include_conditions_until_next_clause_or_section():
    text = (
        "## §1. First section\n"
        "1.1. First clause.\nCondition and exception.\n\n"
        "1.2. Last clause.\nFinal condition and exception.\n\n"
        "## §2. Next section\n"
        "2.1. Next clause.\n"
    )
    points = ai_context.reg_points(text)
    assert points["1.1"] == "1.1. First clause.\nCondition and exception."
    assert points["1.2"] == "1.2. Last clause.\nFinal condition and exception."
    assert "## §2." not in points["1.2"]


def test_render_review__findings_are_sequential_blocks_not_a_table():
    rendered = llm_step.render_review(
        {
            "verdict": "changes_requested",
            "summary": "Needs fixes.",
            "findings": [
                {
                    "severity": "P1",
                    "file": "x.py",
                    "line": 4,
                    "problem": "Broken rule",
                    "evidence": "quoted text",
                    "basis": "§1.1",
                }
            ],
        },
        {"task": "review", "model": "test"},
    )
    assert "| Severity |" not in rendered
    assert "#### Findings" in rendered
    assert "**1. P1 — `x.py`:4**" in rendered
    assert "Evidence: «quoted text»" in rendered


def test_drop_unsupported__quote_from_the_context_survives():
    ctx = "+       me = self._user(c, user_id)\n-        old\n"
    d = {
        "verdict": "changes_requested",
        "findings": [{"evidence": "me = self._user(c, user_id)"}],
        "summary": "",
    }
    out, dropped = llm_step.drop_unsupported(d, "review", ctx)
    assert dropped == 0
    assert len(out["findings"]) == 1
    assert out["verdict"] == "changes_requested"


def test_drop_unsupported__invented_quote_is_dropped_and_verdict_becomes_needs_human():
    d = {
        "verdict": "changes_requested",
        "findings": [{"evidence": "there is no such text in the context"}],
        "summary": "",
    }
    out, dropped = llm_step.drop_unsupported(d, "review", "context without that quote")
    assert dropped == 1
    assert out["findings"] == []
    assert out["verdict"] == "needs_human"


# ---- MCP server ------------------------------------------------------------------------


def _mcp_server():
    spec = importlib.util.spec_from_file_location("sdacha_mcp_server", ROOT / "tools" / "mcp" / "server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_mcp__ping_and_resource_list():
    server = _mcp_server()
    assert server.handle({"jsonrpc": "2.0", "id": 1, "method": "ping"})["result"] == {}
    listed = server.handle({"jsonrpc": "2.0", "id": 2, "method": "resources/list"})
    uris = {r["uri"] for r in listed["result"]["resources"]}
    assert {"contract://openapi", "reglament://REG-QUEUE-2", "skill://rule-change"} <= uris


def test_mcp__draft_reglament_and_foreign_protocol_version_are_rejected():
    server = _mcp_server()
    bad_uri = server.handle(
        {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "reglament://REG-QUEUE-3"}}
    )
    assert bad_uri["error"]["code"] == -32602
    assert bad_uri["error"]["message"].startswith("unknown edition")
    assert "'" not in bad_uri["error"]["message"]  # KeyError text without quotes
    bad_version = server.handle({"jsonrpc": "1.0", "id": 4, "method": "ping"})
    assert bad_version["error"]["code"] == -32600


def test_mcp__server_survives_an_array_instead_of_an_object():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "mcp" / "server.py")],
        input="[]\n",
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT,
    )
    assert proc.returncode == 0, proc.stderr
    answer = json.loads(proc.stdout.splitlines()[0])
    assert answer["error"]["code"] == -32600


# ---- open questions, deltas and the state map ----------------------------------------------

QUESTIONS = (
    "- **Q-01 (blocks `some-change`). Open?** Text.\n"
    "- ~~**Q-02 (blocks `some-change`). Answered?**~~ Closed by D-01.\n"
    "- **Q-03. Does not block?** Text.\n"
)


def test_open_questions__only_unanswered_blocking_ones():
    assert check_refs.open_questions(QUESTIONS) == {"some-change": ["Q-01"]}


@pytest.mark.parametrize("path", ["api/openapi.yaml", "backend/app/rules.py", "frontend/src/view.ts"])
def test_pr_checks__implementation_waits_for_the_owner(path):
    change = "openspec/changes/some-change/tasks.md"
    assert "Q-01" in pr_checks.blocked_by_questions([change, path], QUESTIONS)[0]
    assert pr_checks.blocked_by_questions([change, "design/state-map.md"], QUESTIONS) == []
    assert pr_checks.blocked_by_questions(["openspec/changes/other/tasks.md", path], QUESTIONS) == []


def test_check_refs__requirement_needs_an_existing_basis():
    delta = "## ADDED Requirements\n\n### Requirement: X\nThe system SHALL do it ({}).\n\n#### Scenario: Y\n"
    assert check_refs.requirement_errors("d", delta.format("D-01"), {"D-01"}) == []
    assert "missing D-77" in check_refs.requirement_errors("d", delta.format("D-77"), {"D-01"})[0]
    assert "no reglament reference" in check_refs.requirement_errors("d", delta.format("why not"), set())[0]


def test_check_refs__new_window_status_and_code_need_a_state_map_row():
    contract = check_refs.CONTRACT.read_text(encoding="utf-8")
    state_map = check_refs.STATE_MAP.read_text(encoding="utf-8")
    assert check_refs.state_map_errors(contract, state_map, ["SLOT_TAKEN"]) == []
    changed = contract.replace("enum: [open, cancelled]", "enum: [open, cancelled, closed]")
    errors = check_refs.state_map_errors(changed, state_map, ["SLOT_TAKEN", "BRAND_NEW"])
    assert any("BRAND_NEW" in e for e in errors)
    assert any("Window.status = closed" in e for e in errors)


def test_context__ranges_and_owner_decisions_reach_the_agent():
    assert ai_context.cited_points("§3.3–3.5") == ["3.3", "3.4", "3.5"]
    excerpt = ai_context.decisions_excerpt("see D-11")
    assert "D-11" in excerpt
    assert "D-12" not in excerpt
    assert ai_context.decisions_excerpt("no references") == ""


def test_mcp__decisions_state_map_and_active_changes_are_served():
    server = _mcp_server()
    uris = {r["uri"] for r in server.resources()}
    assert {"decisions://owner", "design://state-map"} <= uris
    for uri in uris:
        assert server.read_resource(uri)[0]
    with pytest.raises(KeyError):
        server.read_resource("change://../specs")
    assert "D-11" in server.call_tool("task_context", {"issue_text": "as in D-11"})
