#!/usr/bin/env python3
"""
Evaluation script for: Question 10
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_tf_list(response: str) -> list:
    """Extract True/False answers from response."""
    response = response.strip().upper()
    # Find T or F patterns
    tf_list = re.findall(r'\b([TF])\b', response)
    return tf_list

def evaluate_llm_response(response: Response_structure) -> tuple:
    expected = ['T', 'T', 'F', 'T', 'T']
    parsed = extract_tf_list(response.answer)
    correct = sum(1 for i, v in enumerate(parsed) if i < len(expected) and v == expected[i])
    _score = correct / 5
    _passed = _score >= 0.5
    _detailed = {"score": correct / 5}
    return (_passed, _detailed, _score, None)




if __name__ == "__main__":
    # Test placeholder
    pass
