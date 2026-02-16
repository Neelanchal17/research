#!/usr/bin/env python3
"""
Evaluation script for performance modeling question.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

EXPECTED = 6300


def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate with strict relative tolerance scoring.

    Scoring:
    - 1.0: Within 2% of expected
    - 0.5: Within 5% of expected
    - 0.0: Outside tolerances
    """
    numbers = re.findall(r"(\d+\.?\d*)", response.answer)
    if numbers:
        parsed = float(numbers[-1])
        # Calculate percentage error for strict threshold scoring

        if EXPECTED != 0:

            pct_err = abs(parsed - EXPECTED) / abs(EXPECTED) * 100

        else:

            pct_err = 100 if parsed != 0 else 0


        # Strict threshold scoring

        if pct_err <= 2:

            score = 1.0

        elif pct_err <= 5:

            score = 0.5

        else:

            score = 0.0

        passed = score >= 0.5
        return (passed, {"score": score, "expected": EXPECTED, "parsed": parsed, "pct_err": pct_err}, score, None)

    return (False, {"score": 0.0, "error": "Could not parse number from response"}, 0.0, None)


if __name__ == "__main__":
    test_response = Response_structure(answer=str(EXPECTED))
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
