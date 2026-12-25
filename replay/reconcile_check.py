"""Measure allocations during reconciliation of a prepared, repetitive rubric."""

import re
import sys
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "skills/eval-run/scripts"))
sys.path.insert(0, str(Path.cwd()))
import score

pattern = re.compile(r"^TOTAL: (\d+)/100", re.MULTILINE)
for repeats in (1, 1000, 50000):
    text = "TOTAL: 35/100\n" * repeats + "TOTAL: 18/100\n"
    corrections, conflicts = [], []
    tracemalloc.start()
    result = score._reconcile_rationale_score(
        10, text, pattern, corrections, 0, (0, 100, True), conflicts
    )
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert not corrections and result == 10
    assert conflicts == [{"sample": 0, "returned": 10, "stated": [18.0, 35.0]}]
    print(f"{repeats:>5} repetitions, {peak:,} peak traced bytes")
