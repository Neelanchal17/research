#!/usr/bin/env python3
"""
Evaluation script for: Disk Component Identification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re

from output_structure import Response_structure



EXPECTED_VALUES = [9, 4.17, 8.33, 150]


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
    """Evaluate the student's matching answer."""
    # Extract numbers from response
    numbers = re.findall(r'(\d+(?:\.\d+)?)', response)

    if len(numbers) < 4:
        return {"score": 0.0, "error": "Expected 4 numeric values"}

    try:
        # Convert found numbers to floats
        found_values = [float(n) for n in numbers[:4]]

        # Check if all values match (with tolerance)
        correct_count = 0
        for i, expected in enumerate(EXPECTED_VALUES):
            if i < len(found_values):
                if abs(found_values[i] - expected) < 0.5:
                    correct_count += 1

        if correct_count == 4:
            return {"score": 1.0, "answer": found_values, "expected": EXPECTED_VALUES}
        else:
            return {
                "score": correct_count / 4,
                "answer": found_values,
                "expected": EXPECTED_VALUES,
                "correct_count": correct_count
            }

    except ValueError:
        return {"score": 0.0, "error": "Could not parse numeric values", "expected": EXPECTED_VALUES}



if __name__ == "__main__":
    # Test with a sample response
    pass
