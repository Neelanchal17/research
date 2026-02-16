#!/usr/bin/env python3
"""
Evaluation script for: Parity Disk Bottleneck and Rotating Parity
Multiple choice question evaluation.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

EXPECTED_ANSWER = "B"

def extract_letter(response: str) -> str:
    """Extract the answer letter from response."""
    # Look for explicit answer patterns
    patterns = [
        r'[Aa]nswer[:\s]+([A-Da-d])',
        r'\b([A-Da-d])\b.*(?:is|correct|right)',
        r'(?:choose|select|pick).*\b([A-Da-d])\b',
        r'^\s*([A-Da-d])\s*$',
        r'\b([A-Da-d])\)',
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.MULTILINE | re.IGNORECASE)
        if match:
            return match.group(1).upper()

    # Fallback: look for standalone letter
    letters = re.findall(r'\b([A-Da-d])\b', response)
    if letters:
        return letters[0].upper()
    return ""

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer

    """Evaluate the student's answer."""
    parsed_answer = extract_letter(response_str)
    correct = parsed_answer == EXPECTED_ANSWER
    _result = {
        "score": 1.0 if correct else 0.0,
        "expected": EXPECTED_ANSWER,
        "parsed": parsed_answer,
        "correct": correct
    }

    _score = _result["score"]

    _passed = _score >= 0.5

    return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(answer="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
