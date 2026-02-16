#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

import re

def extract_numbers(response):
    """Extract comma-separated numbers from response."""
    response = str(response)
    # Split by comma and extract numbers
    parts = response.replace(' ', '').split(',')
    numbers = []
    for part in parts:
        # Find number in each part
        match = re.search(r'[\d.]+', part)
        if match:
            try:
                numbers.append(float(match.group()))
            except:
                pass
    return numbers if numbers else None

def evaluate_llm_response(response: Response_structure) -> tuple:
    """
    Evaluate response for question asking 3 values:
    (a) Total time spent in interrupt handling (ms): 5
    (b) Total I/O time (ms): 1000
    (c) Percentage of time spent on interrupt overhead: 0.5
    """
    response_text = response.answer

    expected = [5, 1000, 0.5]
    parsed = extract_numbers(response_text)

    if parsed is None or len(parsed) == 0:
        _score = 0.0
        _passed = False
        _result = {"score": 0.0, "error": "No numbers found"}
        return (_passed, _result, _score, None)

    # Check each value with 5% tolerance
    correct_count = 0
    results = []
    for i, exp in enumerate(expected):
        if i < len(parsed):
            val = parsed[i]
            if exp != 0:
                is_correct = abs(val - exp) / exp < 0.05
            else:
                is_correct = abs(val) < 0.01
            results.append({"expected": exp, "parsed": val, "correct": is_correct})
            if is_correct:
                correct_count += 1
        else:
            results.append({"expected": exp, "parsed": None, "correct": False})

    _score = correct_count / len(expected)
    _passed = _score >= 0.5
    _result = {"score": _score, "details": results, "correct_count": correct_count, "total": len(expected)}
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="5,1000,0.5")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
