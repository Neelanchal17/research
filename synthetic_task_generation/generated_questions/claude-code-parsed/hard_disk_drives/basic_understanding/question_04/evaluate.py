#!/usr/bin/env python3
"""
Evaluation script for: Sequential vs Random I/O Performance
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re

from output_structure import Response_structure



EXPECTED_ANSWER = "B"


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the LLM response and return (passed, details, score, None)."""
    # Extract answer from response
    response_text = response.answer

    # Call the original evaluate logic
    result = _evaluate_impl(response_text)
    score = result.get("score", 0.0)
    passed = score >= 0.5
    return (passed, result, score, None)


def _evaluate_impl(response: str) -> dict:
    """Evaluate the student's multiple choice answer."""
    response_upper = response.upper()

    # Look for answer patterns like "B", "Answer: B", "(B)", etc.
    patterns = [
        r'\b([A-D])\b(?:\s*\)|\.|\:|\s|$)',  # B) or B. or B: or B
        r'answer\s*(?:is|:)?\s*([A-D])',      # answer is B, answer: B
        r'\(([A-D])\)',                        # (B)
    ]

    for pattern in patterns:
        match = re.search(pattern, response_upper)
        if match:
            answer = match.group(1)
            if answer == EXPECTED_ANSWER:
                return {"score": 1.0, "answer": answer, "expected": EXPECTED_ANSWER}
            else:
                return {"score": 0.0, "answer": answer, "expected": EXPECTED_ANSWER}

    # Check if the expected answer letter appears in the response
    if EXPECTED_ANSWER in response_upper:
        # Make sure it's not part of another word
        if re.search(r'\b' + EXPECTED_ANSWER + r'\b', response_upper):
            return {"score": 1.0, "answer": EXPECTED_ANSWER, "expected": EXPECTED_ANSWER}

    return {"score": 0.0, "error": "Could not parse answer", "expected": EXPECTED_ANSWER}



if __name__ == "__main__":
    # Test with a sample response
    pass
