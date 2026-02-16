#!/usr/bin/env python3
"""
Evaluation script for: SSTF Seek Time Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re

from output_structure import Response_structure



EXPECTED_ANSWER = "10500"
EXPECTED_NUMERIC = 10500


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

    if not numbers:
        return {"score": 0.0, "error": "No numeric answer found"}

    # Check if any number is close to expected
    for num_str in numbers:
        try:
            num = float(num_str)
            if abs(num - EXPECTED_NUMERIC) < 0.5:
                return {"score": 1.0, "answer": num, "expected": EXPECTED_NUMERIC}
        except ValueError:
            continue

    # Check the last number (most likely to be the final answer)
    try:
        last_num = float(numbers[-1])
        if abs(last_num - EXPECTED_NUMERIC) < 0.5:
            return {"score": 1.0, "answer": last_num, "expected": EXPECTED_NUMERIC}
    except ValueError:
        pass

    return {"score": 0.0, "parsed_numbers": numbers, "expected": EXPECTED_NUMERIC}



if __name__ == "__main__":
    # Test with a sample response
    pass
