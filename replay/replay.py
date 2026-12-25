"""Exercise the project's fake runner from a local checkout. No API calls."""

import contextlib
import io
import sys
import tempfile
from pathlib import Path

repo = Path.cwd()
sys.path[:0] = [str(repo), str(repo / "tests"), str(repo / "skills/eval-run/scripts")]
import score
from test_agent_judge import _agent_judge, _config, _make_fake_runner, _patched_runners


def replay(name, rationales, *, check=True, mode="file"):
    judge = _agent_judge(
        feedback_type="int", score_range=[0, 5], samples=len(rationales)
    )
    if check:
        judge.score_from_rationale = r"^TOTAL: (\d+)/5"
    config = _config(judge)
    fake = _make_fake_runner(
        [{"score": 5, "rationale": rat} for rat in rationales], mode=mode
    )
    with tempfile.TemporaryDirectory() as tmp, _patched_runners(fake):
        case_dir = Path(tmp) / "case-001"
        case_dir.mkdir()
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            result = score.score_cases(score.load_judges(config), [case_dir], config)
    rec = result["per_case"][case_dir.name][judge.name]
    assert not rec.get("error")
    assert rec["rationale"] in [r[:800] for r in rationales]
    if "sample_rationales" in rec:
        assert [r["rationale"] for r in rec["sample_rationales"]] == [
            r[:800] for r in rationales
        ]
    print(
        name,
        rec["value"],
        len(rec.get("score_corrections", [])),
        len(rec.get("score_rationale_conflicts", [])),
        len(rec["rationale"]),
    )


prefix = "Detailed rubric notes.\n" * 40
print("case value corrections conflicts stored_chars")
replay("short", ["TOTAL: 3/5"])
replay("crosses_cap", ["x" * 795 + "\nTOTAL: 3/5"])
replay("long", [prefix + "TOTAL: 3/5"])
replay("long_stdout", [prefix + "TOTAL: 3/5"], mode="stdout")
replay("long_3_samples", [prefix + f"TOTAL: {v}/5" for v in [3, 4, 3]])
replay("conflicting", ["TOTAL: 2/5\n" + prefix + "TOTAL: 3/5"])
replay("already_agrees", [prefix + "TOTAL: 5/5"])
replay("no_total", [prefix])
replay("option_off", [prefix + "TOTAL: 3/5"], check=False)
