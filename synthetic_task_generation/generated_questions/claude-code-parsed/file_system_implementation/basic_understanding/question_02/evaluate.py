#!/usr/bin/env python3
"""
Evaluation script for: Basic Understanding Question 2: Directory Implementation
"""

import sys
import os
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def extract_letter(response: str) -> str:
    """Extract a single letter answer from the response."""
    response = response.strip().upper()

    # Direct single letter
    if response in ['A', 'B', 'C', 'D']:
        return response

    # Look for patterns like "Answer: B" or "The answer is B"
    patterns = [
        r'\b([A-D])\)',
        r'\b([A-D])\.',
        r'answer[:\s]+([A-D])\b',
        r'\b([A-D])\b'
    ]

    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()

    return ""


def evaluate_llm_response(response: Response_structure) -> tuple:
    expected = "B"
    parsed = extract_letter(response.answer)
    score = 1.0 if parsed == expected else 0.0
    passed = score >= 0.5
    detailed_result = {"score": score, "parsed_answer": parsed, "expected": expected}
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(answer="B")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
