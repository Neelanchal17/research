#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD Basic Understanding - Question 15
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

EXPECTED_ANSWER = "B"

def extract_letter(response: str) -> str:
    """Extract the answer letter from response."""
    # Look for patterns like "A)", "A.", "Answer: A", etc.
    patterns = [
        r'\b([A-D])\)',
        r'\b([A-D])\.',
        r'[Aa]nswer[:\s]+([A-D])',
        r'^\s*([A-D])\s*$',
        r'\b([A-D])\b'
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.MULTILINE)
        if match:
            return match.group(1).upper()
    return ""

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's answer."""
    parsed = extract_letter(response.answer)
    correct = parsed == EXPECTED_ANSWER
    _result = {
        "score": 1.0 if correct else 0.0,
        "parsed_answer": parsed,
        "expected_answer": EXPECTED_ANSWER,
        "correct": correct
    }
    _score = _result.get("score", 0.0)
    _passed = _score >= 0.5
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = "B"
    result = evaluate(test_response)
    print(f"Test result: {result}")
