#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

import re

def extract_states(response):
    """Extract BUSY/READY/ERROR states from response."""
    response = response.strip().upper()
    # Find all occurrences of BUSY, READY, ERROR
    states = re.findall(r'\b(BUSY|READY|ERROR)\b', response)
    return ','.join(states) if states else ''

def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate fill-in-the-blank question about device status states.
    Expected: BUSY, READY, ERROR (in that order)
    """
    response_text = response.answer

    expected = ["BUSY", "READY", "ERROR"]
    parsed = extract_states(response_text)
    parsed_list = parsed.split(',') if parsed else []

    # Check each answer with partial credit
    correct_count = 0
    for i, exp in enumerate(expected):
        if i < len(parsed_list) and parsed_list[i] == exp:
            correct_count += 1

    _score = correct_count / len(expected)
    _passed = _score >= 0.5
    _result = {"score": _score, "expected": ','.join(expected), "parsed": parsed}
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="BUSY,READY,ERROR")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
