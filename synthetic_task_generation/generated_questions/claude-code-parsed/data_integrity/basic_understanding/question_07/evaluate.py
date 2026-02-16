#!/usr/bin/env python3
"""
Evaluation script for: Question 07
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_number(response: str) -> float:
    """Extract a numerical answer from response."""
    response = str(response)
    # Look for decimal numbers
    numbers = re.findall(r'(\d+\.\d+|\d+)', response)
    if numbers:
        return float(numbers[-1])
    return None

def evaluate_llm_response(response: Response_structure) -> tuple:
    expected = 0.195
    parsed = extract_number(response.answer)
    # Accept answers within tolerance
    correct = abs(parsed - expected) < 0.01 if parsed is not None else False
    _score = 1.0 if correct else 0.0
    _passed = _score >= 0.5
    _detailed = {"score": 1.0 if correct else 0.0}
    return (_passed, _detailed, _score, None)




if __name__ == "__main__":
    # Test placeholder
    pass
