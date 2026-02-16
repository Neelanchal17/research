#!/usr/bin/env python3
"""
Evaluation script for: Crash Consistency - Metadata vs Data Journaling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

def extract_tf_list(response: str) -> list:
    """Extract a list of T/F answers from response."""
    response = response.upper()
    tf_list = re.findall(r'\b([TF])\b', response)
    return tf_list

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer
    expected = ['T', 'F', 'T', 'T', 'T', 'T', 'T', 'F']
    parsed = extract_tf_list(response_str)
    correct = sum(1 for i, v in enumerate(parsed) if i < 8 and v == expected[i])
    score = correct / 8
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="T,F,T,T,T,T,T,F")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
