#!/usr/bin/env python3
"""
Evaluation script for: RAID Level Comparison for Sequential Workload
Calculation/numerical answer evaluation.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

EXPECTED_VALUE = 2000

def extract_number(response: str) -> float:
    """Extract the numerical answer from response."""
    response = str(response)
    # Look for numbers, prefer the last one as it's usually the final answer
    numbers = re.findall(r'(\d+(?:\.\d+)?)', response)
    if numbers:
        return float(numbers[-1])
    return None

def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate with strict relative tolerance scoring.

    Scoring:
    - 1.0: Within 2% of expected
    - 0.5: Within 5% of expected
    - 0.0: Outside tolerances
    """
    response_str = response.answer
    parsed_value = extract_number(response_str)

    if parsed_value is None:
        _result = {
            "score": 0.0,
            "expected": EXPECTED_VALUE,
            "parsed": None,
            "error": "Could not extract numerical answer"
        }

        _score = _result["score"]

        _passed = _score >= 0.5

        return (_passed, _result, _score, None)

    # Calculate percentage error for strict threshold scoring
    if EXPECTED_VALUE == 0:
        pct_err = 100 if parsed_value != 0 else 0
    else:
        pct_err = abs(parsed_value - EXPECTED_VALUE) / abs(EXPECTED_VALUE) * 100

    # Strict threshold scoring
    if pct_err <= 2:
        score = 1.0
    elif pct_err <= 5:
        score = 0.5
    else:
        score = 0.0

    _result = {
        "score": score,
        "expected": EXPECTED_VALUE,
        "parsed": parsed_value,
        "pct_err": pct_err
    }


    _score = _result["score"]


    _passed = _score >= 0.5


    return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(answer="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
