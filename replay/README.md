# Judge rationale replay

[Issue 367](https://github.com/fullsend-ai/agent-eval-harness/issues/367) concerns a judge that states its total after the first 800 characters. The fake runner supplies a numeric score of 5. Its rubric total is 3. The original scorer stores 5 because it checks only the excerpt. The patch checks the full text, records the correction, and stores 800 characters in the case and sample records.

An additional case gives two contradictory totals on opposite sides of the cutoff. The original scorer applies the first one. With the fix it records a conflict and retains the returned score. Short answers, missing totals, agreeing scores and a disabled cross-check give identical results. These are synthetic examples. They give no estimate of how often real judges make this error.

## Reproduce

From this fork's `reproduce/long-rationale` branch, with Python 3.12, pytest 9.2.0, PyYAML 6.0.5 and Jinja2 3.1.6 installed, run the following commands. The two scripts exercise the agent and runner-backed prompt paths offline. They check the saved excerpt and the prompt scorer's public two-element tuple.

```sh
git worktree add --detach ../before d6964828460a482dd07df3716f72a767966ad4f0
git worktree add --detach ../after eb245dec13b2d910bb1a5b8f1f8d466bbd279c01
scripts="$PWD/replay"
(cd ../before && python -I -B "$scripts/replay.py" && python -I -B "$scripts/llm_check.py" --baseline)
(cd ../after && python -I -B "$scripts/replay.py" && python -I -B "$scripts/llm_check.py")
```

See [before](baseline.txt) and [after](judge.txt) for the agent results. Applying only the new tests to the original scorer produces three failures alongside 570 passes. All 573 pass with the fix.

```sh
cd ../after
python -m pytest -q tests/test_agent_judge.py tests/test_judge_score_integrity.py \
  tests/test_score_range_enforcement.py tests/test_llm_rubric_scoring.py \
  tests/test_judge_parallelism.py tests/test_score_builtin.py
```

## Repeated matches

Run `python -I -B "$scripts/reconcile_check.py"` in the earlier fix at `1b9b83b0f6d6f93bc257c5130c4c583a4535b099` and in the revised fix at `eb245de`. Both versions return the original score and record the two distinct totals in sorted order. These are peak Python allocations traced during the check on CPython 3.12. Input generation, storage and JSON decoding are outside the measurement.

| Repeated total lines followed by one different total | Original check (bytes) | Streaming check (bytes) |
|---:|---:|---:|
| 1 | 1,228 | 2,045 |
| 1,000 | 84,355 | 2,045 |
| 50,000 | 4,236,355 | 2,045 |

The revised check keeps one entry per distinct finite score for conflict reporting. It reads the entire rationale and sets no new length limit. A rubric with many **distinct** totals can still require more memory.

## Overlap with PR 372

[PR 372](https://github.com/fullsend-ai/agent-eval-harness/pull/372) changes the same two calls in the sampling loop. The [alternative patch](on-pr-372.patch) applies **only** to that PR's commit `250fb39b4651d6f5e14ba3ca05de7254a2282282` on a clean checkout. It passes the full rationale into that version's `_checked_value` and stores only the excerpt. The same command passed 581 tests on the combination. Both replays agreed with the results above. The full integration suite was outside this check.

Prepared with Codex.
