#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

import re

def extract_tf_list(response):
    """Extract True/False answers from response."""
    response = response.strip().upper()
    # Find all T/F or TRUE/FALSE occurrences
    matches = re.findall(r'\b(TRUE|FALSE|T|F)\b', response)
    # Normalize to T/F
    result = []
    for m in matches:
        if m in ['TRUE', 'T']:
            result.append('T')
        elif m in ['FALSE', 'F']:
            result.append('F')
    return result

def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate True/False questions (6 items).
    Expected: T,T,T,F,T,T
    """
    response_text = response.answer

    expected = ['T', 'T', 'T', 'F', 'T', 'T']
    parsed_list = extract_tf_list(response_text)

    # Check each answer with partial credit
    correct_count = 0
    for i, exp in enumerate(expected):
        if i < len(parsed_list) and parsed_list[i] == exp:
            correct_count += 1

    _score = correct_count / len(expected)
    _passed = _score >= 0.5
    _result = {"score": _score, "expected": ','.join(expected), "parsed": ','.join(parsed_list)}
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="T,T,T,F,T,T")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
