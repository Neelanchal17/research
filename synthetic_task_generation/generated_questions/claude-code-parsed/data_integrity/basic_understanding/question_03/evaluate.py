#!/usr/bin/env python3
"""
Evaluation script for: Question 03
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_letters(response: str) -> set:
    """Extract multiple letter answers from response."""
    response = response.strip().upper()
    # Find all capital letters A-E
    letters = set(re.findall(r'\b([A-E])\b', response))
    return letters

def evaluate_llm_response(response: Response_structure) -> tuple:
    expected = {"A", "B", "C", "D"}
    parsed = extract_letters(response.answer)
    if parsed == expected:
        _score = 1.0
        _passed = _score >= 0.5
        _detailed = {"score": 1.0}
        return (_passed, _detailed, _score, None)
    intersection = len(parsed & expected)
    union = len(parsed | expected)
    _score = intersection / union if union > 0 else 0.0
    _passed = _score >= 0.5
    _detailed = {"score": intersection / union if union > 0 else 0.0}
    return (_passed, _detailed, _score, None)




if __name__ == "__main__":
    # Test placeholder
    pass
