#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Evaluation script for: Hard Disk Drives Basic Understanding
"""

import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

EXPECTED_ANSWERS = {
    "q1": "B",
    "q2": "B",
    "q3": "B",
    "q4": "C"
}

def normalize_answer(answer: str) -> str:
    """Extract just the letter from an answer."""
    answer = answer.strip().upper()
    # Handle True/False conversion for Q3
    if "TRUE" in answer and "FALSE" not in answer:
        return "A"
    if "FALSE" in answer:
        return "B"
    match = re.search(r'\b([A-D])\b', answer)
    if match:
        return match.group(1)
    return answer[0] if answer else ""

def evaluate_llm_response(response: Response_structure):
    results = {}
    correct = 0
    total = len(EXPECTED_ANSWERS)

    for q_num, expected in EXPECTED_ANSWERS.items():
        student_answer = normalize_answer(getattr(response, q_num, ""))
        is_correct = student_answer == expected
        results[q_num] = {
            "expected": expected,
            "got": student_answer,
            "correct": is_correct
        }
        if is_correct:
            correct += 1

    score = correct / total
    passed = score >= 0.5

    return (passed, {
        "score": score,
        "correct": correct,
        "total": total,
        "details": results
    }, score, None)