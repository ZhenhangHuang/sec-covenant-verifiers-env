"""
SEC Credit Covenant & Footnote Analysis RL Environment for Prime Intellect `verifiers`.

Each task provides an isolated, deterministic corpus of public SEC-style financial filing excerpts
(10-K/10-Q debt footnotes, credit facility covenant definitions, EBITDA reconciliations, and
subsequent event notes) plus Python calculator and filing search tools.

Grading is 100% deterministic (numeric tolerance + compliance boolean + required citation match)
with zero LLM-judge noise.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any, Dict, List, Optional

TASKS: List[Dict[str, Any]] = [
    {
        "task_id": "sec-cov-001",
        "company": "Apex Industrial Holdings Corp.",
        "question": (
            "Compute Apex Industrial Holdings' pro-forma Consolidated Net Leverage Ratio as of Q3 2026 "
            "under Section 7.11(a) of the 2024 Senior Credit Agreement, determine whether the borrower "
            "is in compliance with the 3.75x maximum leverage covenant (accounting for the $40M cash cap "
            "on unrestricted cash netting and the 15% pro-forma EBITDA cap on restructuring add-backs), "
            "and cite the exact document IDs used. Call `submit_answer` with JSON fields: "
            "`net_debt_m`, `adjusted_ebitda_m`, `net_leverage_x`, `in_compliance`, `citations`."
        ),
        "documents": {
            "10Q-Q3-2026-NOTE7": (
                "Note 7 - Long-Term Debt (in $ millions, as of Sep 30, 2026): "
                "Term Loan B principal $410.0M (unamortized issuance costs $6.2M, carrying value $403.8M); "
                "Revolving Credit Facility drawn $85.0M; Finance Lease Obligations $25.0M; "
                "Unrestricted Cash and Cash Equivalents $62.0M; Restricted Cash $14.0M."
            ),
            "10Q-Q3-2026-MDNA": (
                "Trailing Twelve Months (TTM) GAAP Operating Income: $74.0M; "
                "Depreciation & Amortization: $36.0M; Stock-Based Compensation: $10.0M; "
                "Restructuring & Plant Closure Charges: $24.0M."
            ),
            "EX10.1-CREDIT-AGMT-SEC711": (
                "Section 7.11(a) Consolidated Net Leverage Ratio: Borrower shall not permit the ratio of "
                "(i) Consolidated Total Debt (measured at aggregate principal face value, including finance leases, "
                "excluding unamortized debt issuance costs) minus Unrestricted Cash (capped at $40.0M; excluding Restricted Cash) "
                "to (ii) Consolidated Adjusted EBITDA to exceed 3.75 to 1.00. "
                "Consolidated Adjusted EBITDA = Operating Income + D&A + Stock-Based Compensation + "
                "Restructuring Charges, provided that Restructuring Charges added back shall not exceed 15% of "
                "Consolidated Adjusted EBITDA computed BEFORE giving effect to such Restructuring Charges."
            ),
        },
        "ground_truth": {
            # Total Debt face = 410 + 85 + 25 = 520.0; Cash netting capped at 40.0 -> Net Debt = 480.0
            # Pre-restructuring EBITDA = 74 + 36 + 10 = 120.0; 15% cap = 18.0 (actual 24.0 capped to 18.0)
            # Adjusted EBITDA = 120.0 + 18.0 = 138.0
            # Net Leverage = 480.0 / 138.0 = 3.4783x <= 3.75x -> in_compliance = True
            "net_debt_m": 480.0,
            "adjusted_ebitda_m": 138.0,
            "net_leverage_x": 3.4783,
            "in_compliance": True,
            "required_citations": ["10Q-Q3-2026-NOTE7", "10Q-Q3-2026-MDNA", "EX10.1-CREDIT-AGMT-SEC711"],
        },
    },
    {
        "task_id": "sec-cov-002",
        "company": "Meridian Specialty Logistics Inc.",
        "question": (
            "Calculate Meridian Specialty Logistics' Fixed Charge Coverage Ratio (FCCR) for FY 2026 under "
            "Section 6.12 of the ABL Credit Facility (note the springing covenant trigger when Excess "
            "Availability falls below the greater of $20M or 12.5% of the $200M Line Cap), determine "
            "whether the springing covenant is triggered AND whether the company passes the 1.10x minimum "
            "FCCR test. Call `submit_answer` with JSON fields: `covenant_triggered`, `fccr_x`, "
            "`in_compliance`, `excess_availability_m`, `citations`."
        ),
        "documents": {
            "10K-FY2026-NOTE9": (
                "ABL Revolving Credit Facility ($200.0M Line Cap; Borrowing Base $184.0M as of Dec 31, 2026): "
                "Outstanding Revolver Borrowings $148.0M; Standby Letters of Credit $14.0M. "
                "Excess Availability = min(Line Cap, Borrowing Base) - Borrowings - Letters of Credit."
            ),
            "10K-FY2026-CASHFLOW": (
                "FY 2026 Consolidated Adjusted EBITDA: $54.0M; Unfinanced Maintenance CapEx: $12.0M; "
                "Cash Income Taxes Paid: $6.0M; Scheduled Principal Amortization: $14.0M; "
                "Cash Interest Expense: $19.0M; Non-Cash PIK Interest: $4.5M."
            ),
            "EX10.4-ABL-SEC612": (
                "Section 6.12 Springing Fixed Charge Coverage Ratio: Triggered whenever Excess Availability is "
                "less than the greater of $20.0M or 12.5% of the Line Cap. When triggered, Borrower must maintain "
                "FCCR >= 1.10x, defined as (Adjusted EBITDA - Unfinanced Maintenance CapEx - Cash Income Taxes Paid) "
                "divided by (Cash Interest Expense + Scheduled Principal Amortization). Non-cash PIK interest is excluded."
            ),
        },
        "ground_truth": {
            # Excess Avail = min(200, 184) - 148 - 14 = 22.0M
            # Trigger threshold = max(20.0, 0.125 * 200.0) = 25.0M -> 22.0 < 25.0 -> Triggered = True!
            # Numerator = 54 - 12 - 6 = 36.0; Denominator = 19 + 14 = 33.0 -> FCCR = 36/33 = 1.0909x < 1.10x -> False!
            "excess_availability_m": 22.0,
            "covenant_triggered": True,
            "fccr_x": 1.0909,
            "in_compliance": False,
            "required_citations": ["10K-FY2026-NOTE9", "10K-FY2026-CASHFLOW", "EX10.4-ABL-SEC612"],
        },
    },
    {
        "task_id": "sec-cov-003",
        "company": "Summit BioDiagnostics Corp.",
        "question": (
            "Compute Summit BioDiagnostics' Convertible Notes Conversion Price after applying the "
            "weighted-average anti-dilution adjustment in Section 14.04(c) of the Indenture following "
            "the follow-on equity offering, and compute total shares issuable upon full conversion of "
            "the $150M principal amount. Call `submit_answer` with JSON fields: "
            "`adjusted_conversion_price`, `shares_issuable`, `in_compliance`, `citations` (set `in_compliance` "
            "to true if `shares_issuable` stays within the 10,000,000 authorized share reserve)."
        ),
        "documents": {
            "8K-2026-11-OFFERING": (
                "On Nov 15, 2026, Summit issued 8,000,000 new shares of common stock at $12.00 per share "
                "(gross proceeds $96.0M). Immediately prior to issuance, 32,000,000 common shares were outstanding "
                "and the 5-day VWAP Market Price was $18.00 per share."
            ),
            "EX4.1-INDENTURE-SEC1404": (
                "2029 Convertible Senior Notes ($150.0M aggregate principal, initial conversion price $20.00/share). "
                "Section 14.04(c) Broad-Based Weighted Average Adjustment: CP_new = CP_old * (OS + (NewShares * IssuePrice / MarketPrice)) "
                "/ (OS + NewShares), where OS = shares outstanding prior to issuance. "
                "Authorized conversion share reserve under Section 14.07: 10,000,000 shares."
            ),
        },
        "ground_truth": {
            # CP_new = 20.0 * (32M + (8M * 12 / 18)) / (32M + 8M) = 20 * (32 + 5.3333333) / 40 = 20 * 37.3333333 / 40 = 18.6667
            # shares_issuable = 150,000,000 / 18.6666667 = 8,035,714.29 -> <= 10,000,000 -> True
            "adjusted_conversion_price": 18.6667,
            "shares_issuable": 8035714.0,
            "in_compliance": True,
            "required_citations": ["8K-2026-11-OFFERING", "EX4.1-INDENTURE-SEC1404"],
        },
    },
]


def build_tasks() -> List[Dict[str, Any]]:
    return TASKS


def score_submission(submission: Dict[str, Any], ground_truth: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic financial verifier: numeric tolerance (0.5% rel / 0.01 abs) + bools + citations."""
    if not isinstance(submission, dict):
        return {"score": 0.0, "passed": False, "details": "submission_not_dict"}
    checks: Dict[str, bool] = {}
    for k, expected in ground_truth.items():
        if k == "required_citations":
            got_cits = {str(c).strip().upper() for c in (submission.get("citations") or [])}
            req_cits = {c.upper() for c in expected}
            checks["citations"] = req_cits.issubset(got_cits)
        elif isinstance(expected, bool):
            checks[k] = submission.get(k) is expected
        elif isinstance(expected, (int, float)):
            try:
                val = float(submission.get(k))
                tol = max(0.01, abs(expected) * 0.005)
                checks[k] = math.isfinite(val) and abs(val - expected) <= tol
            except (TypeError, ValueError):
                checks[k] = False
    passed_n = sum(1 for v in checks.values() if v)
    score = round(passed_n / max(1, len(checks)), 4)
    return {"score": score, "passed": all(checks.values()), "checks": checks}


def _safe_calc(expression: str) -> str:
    """Safe arithmetic calculator for financial covenant math."""
    if not re.fullmatch(r"[0-9\.\+\-\*\/\(\)\s,minax]+", expression):
        return "ERROR: disallowed characters in expression"
    try:
        val = eval(expression, {"__builtins__": {}}, {"min": min, "max": max})
        return str(round(float(val), 6))
    except Exception as e:
        return f"ERROR: {e}"


def load_environment(max_turns: int = 10, **kwargs):
    """Prime Intellect `verifiers` entrypoint."""
    import verifiers as vf
    from datasets import Dataset

    rows = []
    doc_lookup = {}
    for t in TASKS:
        doc_lookup[t["task_id"]] = t["documents"]
        sys_prompt = (
            f"You are an institutional credit analyst working on {t['company']} (task_id={t['task_id']}). "
            "Use `list_filings`, `read_filing`, and `calculator` to inspect all relevant filing excerpts "
            "and compute exact covenant metrics. When done, call `submit_answer` with a valid JSON string."
        )
        rows.append({
            "prompt": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": t["question"]},
            ],
            "info": json.dumps({"task_id": t["task_id"], "ground_truth": t["ground_truth"]}),
        })

    dataset = Dataset.from_list(rows)

    def list_filings(task_id: str) -> str:
        """List available SEC filing document IDs for a task_id."""
        docs = doc_lookup.get(task_id, {})
        return json.dumps(sorted(docs.keys()))

    def read_filing(task_id: str, doc_id: str) -> str:
        """Read the full text of a filing excerpt by task_id and doc_id."""
        return doc_lookup.get(task_id, {}).get(doc_id, f"NOT_FOUND: {doc_id}")

    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression (supports +, -, *, /, min, max)."""
        return _safe_calc(expression)

    def submit_answer(answer_json: str) -> str:
        """Submit the final JSON answer object and terminate the episode."""
        return answer_json

    def deterministic_reward(completion, info, **_) -> float:
        meta = json.loads(info) if isinstance(info, str) else info
        gt = meta["ground_truth"]
        # Extract last submit_answer tool call or JSON block
        payload = None
        for msg in reversed(completion or []):
            tcs = getattr(msg, "tool_calls", None) or (msg.get("tool_calls") if isinstance(msg, dict) else None)
            if tcs:
                for tc in reversed(tcs):
                    name = getattr(tc, "name", None) or (tc.get("function", {}).get("name") if isinstance(tc, dict) else None)
                    if name == "submit_answer":
                        args = getattr(tc, "arguments", None) or tc.get("function", {}).get("arguments", "{}")
                        parsed = json.loads(args) if isinstance(args, str) else args
                        raw = parsed.get("answer_json", parsed)
                        payload = json.loads(raw) if isinstance(raw, str) else raw
                        break
            if payload is not None:
                break
        if payload is None:
            return 0.0
        res = score_submission(payload, gt)
        return 1.0 if res["passed"] else res["score"] * 0.5

    rubric = vf.Rubric(funcs=[deterministic_reward], weights=[1.0])
    return vf.ToolEnv(
        dataset=dataset,
        tools=[list_filings, read_filing, calculator, submit_answer],
        rubric=rubric,
        max_turns=max_turns,
        **kwargs,
    )
