#!/usr/bin/env python3
"""
Evaluation script for: I/O Scheduling Algorithm Characteristics
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re

from output_structure import Response_structure



EXPECTED_ANSWERS = {'A', 'C', 'E'}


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
    """Evaluate the student's multiple choice answer (multiple selection)."""
    response_upper = response.upper()

    # Extract all letter answers (A-E)
    found_answers = set(re.findall(r'\b([A-E])\b', response_upper))

    # Calculate score based on correct selections
    correct = found_answers & EXPECTED_ANSWERS
    incorrect = found_answers - EXPECTED_ANSWERS
    missed = EXPECTED_ANSWERS - found_answers

    # Full credit only if exact match
    if found_answers == EXPECTED_ANSWERS:
        return {"score": 1.0, "answer": sorted(found_answers), "expected": sorted(EXPECTED_ANSWERS)}

    # Partial credit: correct / (correct + incorrect + missed)
    if len(correct) > 0:
        partial_score = len(correct) / (len(EXPECTED_ANSWERS) + len(incorrect))
        return {
            "score": partial_score,
            "answer": sorted(found_answers),
            "expected": sorted(EXPECTED_ANSWERS),
            "correct": sorted(correct),
            "incorrect": sorted(incorrect),
            "missed": sorted(missed)
        }

    return {"score": 0.0, "answer": sorted(found_answers), "expected": sorted(EXPECTED_ANSWERS)}



if __name__ == "__main__":
    # Test with a sample response
    pass
