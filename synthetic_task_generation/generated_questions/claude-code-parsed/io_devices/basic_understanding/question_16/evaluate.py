#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

import re

def extract_letter(response):
    response = response.strip().upper()
    patterns = [r'\b([A-D])\)', r'\b([A-D])\.', r'answer[:\s]+([A-D])\b', r'^([A-D])$', r'\b([A-D])\b']
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return ''

def evaluate_llm_response(response: Response_structure) -> tuple:
    # Extract the response field
    response_text = response.answer

    expected = "A"
    parsed = extract_letter(response_text)
    _score = 1.0 if parsed == expected else 0.0
    _passed = _score >= 0.5
    _result = {"score": _score}
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="A")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
