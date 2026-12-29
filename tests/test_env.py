from sec_covenant_rl.env import build_tasks, score_submission, _safe_calc


def test_gold_answers_pass_100_percent():
    for task in build_tasks():
        gt = dict(task["ground_truth"])
        cits = gt.pop("required_citations")
        submission = {**gt, "citations": cits}
        res = score_submission(submission, task["ground_truth"])
        assert res["passed"] is True, f"{task['task_id']} failed: {res}"
        assert res["score"] == 1.0


def test_wrong_answer_fails_deterministically():
    t0 = build_tasks()[0]
    bad = {"net_debt_m": 458.0, "adjusted_ebitda_m": 144.0, "net_leverage_x": 3.18, "in_compliance": True, "citations": []}
    res = score_submission(bad, t0["ground_truth"])
    assert res["passed"] is False
    assert res["score"] < 0.5


def test_calculator_safety():
    assert _safe_calc("(410 + 85 + 25) - min(62, 40)") == "480.0"
    assert _safe_calc("__import__('os').system('id')").startswith("ERROR:")
