from collections.abc import Callable
from .models import Judgment, Outcome


def evaluate(tasks: dict[str, Outcome], agent: Callable[[str], Outcome], k: int = 10) -> dict:
    """agent は呼び出しごとに初期状態から実行すること。例外は失敗として数える。"""
    if not tasks or k < 1:
        raise ValueError("タスクと k が必要です")
    passed, failures, false_match = 0, [], 0
    match_total = match_passed = 0
    for task_id, expected in tasks.items():
        ok = True
        for trial in range(k):
            try:
                actual = agent(task_id)
            except Exception as e:
                ok = False
                failures.append((task_id, trial, f"error: {type(e).__name__}"))
                continue
            if actual != expected:
                ok = False
                failures.append((task_id, trial, f"{actual.judgment.value}/{actual.reason.value}"))
            if actual.judgment == Judgment.MATCH and expected.judgment != Judgment.MATCH:
                false_match += 1
        passed += ok
        if expected.judgment == Judgment.MATCH:
            match_total += 1
            match_passed += ok
    return {
        "k": k,
        "pass_pow_k": passed / len(tasks),
        "false_match": false_match,
        "match_pass_rate": match_passed / match_total if match_total else None,
        "failures": failures,
    }
