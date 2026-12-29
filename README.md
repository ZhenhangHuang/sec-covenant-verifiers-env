# SEC Credit Covenant & Footnote Analysis RL Environment (`verifiers`)

A deterministic, multi-step financial RL environment compatible with Prime Intellect's [`verifiers`](https://github.com/PrimeIntellect-ai/verifiers) library.

## Why this environment?
Frontier LLMs routinely fail institutional credit covenant math when multiple traps combine across SEC 10-K/10-Q/8-K filings:
- **Debt face value vs. carrying value** (unamortized debt issuance costs excluded from covenant debt)
- **Capped unrestricted cash netting** & restricted cash exclusions
- **Percentage-capped EBITDA add-backs** (computed *before* giving effect to the add-back)
- **Springing ABL covenants** (`max($20M, 12.5% * Line Cap)`) & non-cash PIK exclusions
- **Broad-based weighted-average convertible anti-dilution adjustments**

Grading is **100% deterministic** (`score_submission`) with numeric tolerance, boolean compliance checks, and required document citation verification—zero noisy LLM judges.

## Quick Start

```bash
pip install -e .
pytest -q
```

```python
from sec_covenant_rl import load_environment
env = load_environment(max_turns=10)
```

## Expansion
This public starter contains 3 verified credit-covenant tasks. A full 30-run frontier-calibrated US SEC & Delaware Corporate Law suite (Claude Sonnet 4.6 0/5, GPT-6 ≤ 2/5) and a 45-day multi-system Enterprise AP Close sandbox are available for full-scale training & evaluation.

## License
Apache-2.0
