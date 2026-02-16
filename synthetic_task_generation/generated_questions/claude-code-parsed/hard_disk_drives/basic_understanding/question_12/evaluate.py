#!/usr/bin/env python3
"""
Evaluation script for: True/False HDD Concepts
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re

from output_structure import Response_structure



EXPECTED_ANSWERS = ['T', 'T', 'F', 'T', 'T', 'F']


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
    """Evaluate the student's True/False answers."""
    response_upper = response.upper()

    # Extract T/F values
    # Look for patterns like T,T,F,T,T,F or T T F T T F or TRUE FALSE etc
    tf_pattern = re.findall(r'\b(TRUE|FALSE|T|F)\b', response_upper)

    # Convert TRUE/FALSE to T/F
    found_answers = []
    for val in tf_pattern:
        if val == 'TRUE':
            found_answers.append('T')
        elif val == 'FALSE':
            found_answers.append('F')
        else:
            found_answers.append(val)

    if len(found_answers) < 6:
        return {"score": 0.0, "error": "Expected 6 True/False answers", "found": found_answers}

    # Compare answers
    correct_count = 0
    for i, expected in enumerate(EXPECTED_ANSWERS):
        if i < len(found_answers) and found_answers[i] == expected:
            correct_count += 1

    if correct_count == 6:
        return {"score": 1.0, "answer": found_answers[:6], "expected": EXPECTED_ANSWERS}
    else:
        return {
            "score": correct_count / 6,
            "answer": found_answers[:6],
            "expected": EXPECTED_ANSWERS,
            "correct_count": correct_count
        }



if __name__ == "__main__":
    # Test with a sample response
    pass
