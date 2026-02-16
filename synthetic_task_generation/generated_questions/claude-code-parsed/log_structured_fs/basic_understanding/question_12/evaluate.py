#!/usr/bin/env python3
"""
Evaluation script for: Basic Understanding Question 12: Segment Utilization and Cleaning Cost
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re


EXPECTED_ANSWER = ""


def extract_letter(response: str) -> str:
    """Extract the MCQ answer letter from response."""
    # Look for patterns like "A)", "Answer: A", "The answer is A"
    patterns = [
        r'\b([A-D])\)',
        r'[Aa]nswer[:\s]+([A-D])',
        r'\b([A-D])\b'
    ]
    for pattern in patterns:
        match = re.search(pattern, response)
        if match:
            return match.group(1).upper()
    return ""


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer

    """Evaluate the MCQ response_str."""
    parsed = extract_letter(response_str)
    correct = parsed == EXPECTED_ANSWER
    result_score = 1.0 if correct else 0.0
    passed = result_score >= 0.5
    return (passed, {"score": result_score}, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(answer="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
