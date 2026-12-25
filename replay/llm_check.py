"""Check the runner-backed prompt judge path with a fake stdout-only reply."""

import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

repo = Path.cwd()
sys.path[:0] = [str(repo), str(repo / "tests"), str(repo / "skills/eval-run/scripts")]
import score
from test_agent_judge import JudgeConfig, _config

notes = "Detailed rubric notes.\n" * 40
rationale = notes + "TOTAL: 3/5"
verdict = json.dumps({"score": 5, "rationale": rationale})
judge = JudgeConfig(
    name="rating",
    prompt="Grade this response.",
    feedback_type="int",
    score_range=[0, 5],
    score_from_rationale=r"^TOTAL: (\d+)/5",
)
config = _config(judge, judge_model="runner:/gpt-5.4-medium")
with tempfile.TemporaryDirectory() as tmp:
    case_dir = Path(tmp) / "case-001"
    case_dir.mkdir()
    workspace = Path(tmp) / "workspace"

    def fake_runner(*args, **kwargs):
        workspace.mkdir()
        return (
            SimpleNamespace(exit_code=0, stdout=verdict, stderr=""),
            verdict,
            workspace,
        )

    with (
        patch("score.run_prompt_via_runner", side_effect=fake_runner),
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        judges = score.load_judges(config)
        direct = judges[0][1](outputs={"files": {"response.txt": "abc"}})
        assert direct == (5, rationale[:800])
        result = score.score_cases(judges, [case_dir], config)
    rec = result["per_case"][case_dir.name][judge.name]
    assert not rec.get("error"), rec
    assert rec["rationale"] == rationale[:800]
    assert rec["value"] == (5 if "--baseline" in sys.argv else 3)
    assert len(rec.get("score_corrections", [])) == int("--baseline" not in sys.argv)
    print(
        "runner_llm",
        rec["value"],
        len(rec.get("score_corrections", [])),
        len(rec["rationale"]),
    )
