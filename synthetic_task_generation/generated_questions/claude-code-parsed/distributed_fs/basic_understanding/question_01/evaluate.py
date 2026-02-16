#!/usr/bin/env python3
"""
Evaluation script for: NFS Stateless Protocol Design
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re

def extract_letter(response: str) -> str:
    """Extract a single letter answer (A, B, C, or D) from response."""
    response = response.strip().upper()
    if response in ['A', 'B', 'C', 'D']:
        return response
    patterns = ['answer[:\\s]+([A-D])', '\\b([A-D])\\)', '\\b([A-D])\\b']
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return ''

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer
    expected = "B"
    parsed = extract_letter(response_str)
    result_score = 1.0 if parsed == expected else 0.0
    passed = result_score >= 0.5
    return (passed, {"score": result_score}, result_score, None)




if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(answer="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
