#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

import re

def extract_numbers(response):
    """Extract comma-separated numbers from response."""
    response = str(response).strip()
    # Find all digits
    numbers = re.findall(r'\b(\d)\b', response)
    return numbers

def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate ordering question (5 items).
    Expected order: 3,1,5,2,4
    """
    response_text = response.answer

    expected = ['3', '1', '5', '2', '4']
    parsed_list = extract_numbers(response_text)

    # Check each position with partial credit
    correct_count = 0
    for i, exp in enumerate(expected):
        if i < len(parsed_list) and parsed_list[i] == exp:
            correct_count += 1

    _score = correct_count / len(expected)
    _passed = _score >= 0.5
    _result = {"score": _score, "expected": ','.join(expected), "parsed": ','.join(parsed_list)}
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="3,1,5,2,4")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
