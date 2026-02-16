#!/usr/bin/env python3
"""
Evaluation script for: Question 11
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_letter(response: str) -> str:
    """Extract a single letter answer (A, B, C, or D) from response."""
    response = response.strip().upper()
    # Check if response is just the letter
    if response in ['A', 'B', 'C', 'D']:
        return response
    # Try to find pattern like 'Answer: X' or 'The answer is X'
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
    expected = "B"
    parsed = extract_letter(response.answer)
    _score = 1.0 if parsed == expected else 0.0
    _passed = _score >= 0.5
    _detailed = {"score": 1.0 if parsed == expected else 0.0}
    return (_passed, _detailed, _score, None)




if __name__ == "__main__":
    # Test placeholder
    pass
