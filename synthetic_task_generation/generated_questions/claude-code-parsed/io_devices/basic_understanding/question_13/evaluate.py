#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

import re

def extract_number(response):
    response = str(response)
    numbers = re.findall(r'[\d,]+\.?\d*', response.replace(',', ''))
    for n in reversed(numbers):
        try:
            return float(n)
        except:
            pass
    return None

def evaluate_llm_response(response: Response_structure) -> tuple:
    # Extract the response field
    response_text = response.answer

    expected = 1638500
    parsed = extract_number(response_text)
    if parsed is None:
        _score = 0.0
        _passed = False
        _result = {"score": 0.0, "error": "No number found"}
        return (_passed, _result, _score, None)
    correct = abs(parsed - expected) / expected < 0.05 if expected != 0 else parsed == 0
    _score = 1.0 if correct else 0.0
    _passed = _score >= 0.5
    _result = {"score": _score, "expected": expected, "parsed": parsed}
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="1638500")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
