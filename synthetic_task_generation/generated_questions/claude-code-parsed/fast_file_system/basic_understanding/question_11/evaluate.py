#!/usr/bin/env python3
"""
Evaluation script for basic understanding question.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

EXPECTED_ANSWER = 'B'

def extract_letter(response: str) -> str:
    """Extract a single letter answer (A, B, C, or D) from response."""
    response = response.strip().upper()
    if response in ['A', 'B', 'C', 'D']:
        return response
    patterns = [
        r'answer[:\s]+([A-D])',
        r'\b([A-D])\)',
        r'\b([A-D])\b'
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return ''


def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate the LLM response.

    Args:
        response: The structured response from the LLM

    Returns:
        tuple: (passed, detailed_result, score, None)
    """
    parsed = extract_letter(response.answer)
    score = 1.0 if parsed == EXPECTED_ANSWER else 0.0
    passed = score >= 0.5
    return (passed, {'score': score, 'expected': EXPECTED_ANSWER, 'parsed': parsed}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="B")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
