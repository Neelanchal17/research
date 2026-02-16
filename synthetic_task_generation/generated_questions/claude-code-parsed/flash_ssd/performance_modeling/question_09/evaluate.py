#!/usr/bin/env python3
"""
Evaluation script for: Performance Modeling Question 9: Over-Provisioning Impact on Write Amplification
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

EXPECTED_VALUE = 4.55

def extract_number(response: str) -> float:
    """Extract the numerical answer from response."""
    response = str(response)
    import re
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
    parsed_value = extract_number(response.answer)

    if parsed_value is None:
        return (False, {"score": 0.0, "error": "Could not extract numerical answer"}, 0.0, None)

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

    _passed = score >= 0.5
    return (_passed, _result, score, None)

if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(answer=str(4.55))
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
