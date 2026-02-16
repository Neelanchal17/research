#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

import re

def extract_letters(response):
    """Extract multiple letter answers (A-E) from response, return sorted comma-separated string."""
    response = response.strip().upper()
    # Find all letters A-E in the response
    letters = re.findall(r'\b([A-E])\b', response)
    # Remove duplicates and sort
    unique_letters = sorted(set(letters))
    return ','.join(unique_letters)

def normalize_answer(answer):
    """Normalize an answer string to sorted comma-separated letters."""
    # Extract just the letters, remove commas and spaces
    letters = re.findall(r'[A-E]', answer.upper())
    return ','.join(sorted(set(letters)))

def evaluate_llm_response(response: Response_structure) -> tuple:
    # Extract the response field
    response_text = response.answer

    expected = "A"  # Normalized: just the letter(s)
    parsed = extract_letters(response_text)
    expected_normalized = normalize_answer(expected)

    _score = 1.0 if parsed == expected_normalized else 0.0
    _passed = _score >= 0.5
    _result = {"score": _score, "expected": expected_normalized, "parsed": parsed}
    return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="A,")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
