#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_letter(response: str) -> str:
    """Extract the answer letter from a response string."""
    response = response.strip().upper()

    # First try to find a pattern like "Answer: X" or "answer is X"
    match = re.search(r'(?:answer|choice)[\s:is]*([A-D])', response, re.IGNORECASE)
    if match:
        return match.group(1).upper()

    # Look for letter followed by ) or .
    match = re.search(r'([A-D])\s*[).]', response)
    if match:
        return match.group(1).upper()

    # Look for just a single capital letter A-D (simple pattern)
    match = re.search(r'([A-D])', response)
    if match:
        return match.group(1).upper()

    return ""


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.answer

    expected = "C"
    parsed = extract_letter(response_str)
    details = {"score": 1.0 if parsed == expected else 0.0}

    score = details["score"]

    passed = score >= 0.5

    return (passed, details, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
