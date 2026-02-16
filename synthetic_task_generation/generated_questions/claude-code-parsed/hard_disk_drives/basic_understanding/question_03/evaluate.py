#!/usr/bin/env python3
"""
Evaluation script for: Rotational Latency Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re

from output_structure import Response_structure



EXPECTED_A = 6.0  # Full rotation time in ms
EXPECTED_B = 3.0  # Average rotational latency in ms


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the LLM response and return (passed, details, score, None)."""
    # Extract answer from response
    response_text = response.answer

    # Call the original evaluate logic
    result = _evaluate_impl(response_text)
    score = result.get("score", 0.0)
    passed = score >= 0.5
    return (passed, result, score, None)


def _evaluate_impl(response: str) -> dict:
    """Evaluate the student's calculation answer."""
    # Extract numbers from response
    numbers = re.findall(r'(\d+(?:\.\d+)?)', response)

    if len(numbers) < 2:
        return {"score": 0.0, "error": "Expected two numeric answers (a,b format)"}

    # Check if the response contains both correct values
    found_a = False
    found_b = False

    for num_str in numbers:
        try:
            num = float(num_str)
            if abs(num - EXPECTED_A) < 0.5:
                found_a = True
            if abs(num - EXPECTED_B) < 0.5:
                found_b = True
        except ValueError:
            continue

    if found_a and found_b:
        return {"score": 1.0, "expected": f"{EXPECTED_A},{EXPECTED_B}"}

    # Partial credit if one is correct
    if found_a or found_b:
        return {"score": 0.5, "expected": f"{EXPECTED_A},{EXPECTED_B}", "parsed_numbers": numbers}

    return {"score": 0.0, "parsed_numbers": numbers, "expected": f"{EXPECTED_A},{EXPECTED_B}"}



if __name__ == "__main__":
    # Test with a sample response
    pass
