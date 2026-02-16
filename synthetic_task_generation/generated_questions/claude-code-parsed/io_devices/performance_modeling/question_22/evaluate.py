#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Modeling Question 22: Interrupt Rate Capacity Planning
"""

def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate with strict relative tolerance scoring.

    Scoring:
    - 1.0: Within 2% of expected
    - 0.5: Within 5% of expected
    - 0.0: Outside tolerances
    """
    response_str = response.answer
    import re
    expected = 1600000

    numbers = re.findall(r"(\d+\.?\d*)", response_str)
    if numbers:
        parsed = float(numbers[-1])
        # Calculate percentage error for strict threshold scoring

        if expected != 0:

            pct_err = abs(parsed - expected) / abs(expected) * 100

        else:

            pct_err = 100 if parsed != 0 else 0


        # Strict threshold scoring

        if pct_err <= 2:

            _score = 1.0

        elif pct_err <= 5:

            _score = 0.5

        else:

            _score = 0.0

        _passed = _score >= 0.5
        return (_passed, {"score": _score, "expected": expected, "parsed": parsed, "pct_err": pct_err}, _score, None)

    _score = 0.0
    _passed = _score >= 0.5
    return (_passed, {"score": 0.0, "error": "Could not parse number from response"}, _score, None)

if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(answer=str(1600000))
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
