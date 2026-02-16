#!/usr/bin/env python3
"""
Evaluation script for: Crash Consistency - Journal Write Amplification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_number(response: str) -> float:
    """Extract a numerical answer from response."""
    response = str(response)
    numbers = re.findall(r'(\d+(?:\.\d+)?)', response)
    if numbers:
        return float(numbers[-1])
    return None

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer
    expected = 6.5
    parsed = extract_number(response_str)
    if parsed is None:
        score = 0.0
        passed = False
        return (passed, {"score": score, "error": "No number found"}, score, None)
    if expected == 0:
        correct = abs(parsed) < 0.01
    else:
        correct = abs(parsed - expected) / expected < 0.05
    score = 1.0 if correct else 0.0
    passed = score >= 0.5
    return (passed, {"score": score, "expected": expected, "parsed": parsed}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="6.5")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
