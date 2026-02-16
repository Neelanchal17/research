#!/usr/bin/env python3
"""
Evaluation script for: Crash Consistency - Transaction Structure
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_letters(response: str) -> set:
    """Extract multiple letter answers from response."""
    response = response.upper()
    letters = set(re.findall(r'\b([A-E])\b', response))
    return letters

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer
    expected = {'B', 'D', 'C', 'A'}
    parsed = extract_letters(response_str)
    if parsed == expected:
        score = 1.0
    else:
        intersection = len(parsed & expected)
        union = len(parsed | expected)
        score = intersection / union if union > 0 else 0.0
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="A, B, C, D")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
