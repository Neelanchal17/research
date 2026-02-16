#!/usr/bin/env python3
"""
Evaluation script for: LFS Write Buffering Efficiency
"""

import sys
import os
import re
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def extract_letter(response: str) -> str:
    """Extract a single letter answer from response."""
    response = response.strip().upper()
    if response in ['A', 'B', 'C', 'D']:
        return response
    patterns = [
        r'answer[:\s]+([A-D])',
        r'\b([A-D])\)',
        r'^([A-D])$'
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return ''


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for LFS write buffering efficiency.

    Scenario A (4 separate writes):
    Initial (0-3): 4 blocks
    Create /foo (4-7): +4 blocks
    Write 1 (8-10): +3 blocks
    Write 2 (11-13): +3 blocks
    Write 3 (14-16): +3 blocks
    Write 4 (17-19): +3 blocks
    Total: 20 blocks
    Live: 0, 4, 5, 8, 11, 14, 17, 18, 19 = 9 blocks
    Dead: 11 blocks

    Scenario B (single write):
    Initial (0-3): 4 blocks
    Create /foo (4-7): +4 blocks
    Write 4 (8-14): 4 data + 1 inode + 1 imap = +6 blocks
    Total: 14 blocks
    Live: 0, 4, 5, 8, 9, 10, 11, 12, 13 = 9 blocks
    Dead: 5 blocks

    Dead ratio: 11 / 5 = 2.2 -> 2

    Correct answer for buffering: B

    Returns:
        tuple: (passed, detailed_result, score, None)
    """

    # Handle Response_structure object
    if hasattr(response, 'model_dump'):
        data = response.model_dump()
    elif hasattr(response, 'dict'):
        data = response.dict()
    elif isinstance(response, dict):
        data = response
    else:
        data = {}

    scenario_a_total = data.get("scenario_a_total", -1)
    scenario_b_total = data.get("scenario_b_total", -1)
    scenario_a_dead = data.get("scenario_a_dead", -1)
    scenario_b_dead = data.get("scenario_b_dead", -1)
    dead_ratio = data.get("dead_ratio", -1)
    buffering_reason = data.get("buffering_reason", "")

    # Expected values
    expected_a_total = 20
    expected_b_total = 14
    expected_a_dead = 11
    expected_b_dead = 5
    expected_ratio = 2  # 11/5 = 2.2, rounded to 2
    expected_reason = "B"

    score = 0.0

    # Each answer worth ~16.67%
    if scenario_a_total == expected_a_total:
        score += 0.167
    if scenario_b_total == expected_b_total:
        score += 0.167
    if scenario_a_dead == expected_a_dead:
        score += 0.167
    if scenario_b_dead == expected_b_dead:
        score += 0.167
    if dead_ratio == expected_ratio:
        score += 0.167

    parsed_reason = extract_letter(buffering_reason) if buffering_reason else ""
    if parsed_reason == expected_reason:
        score += 0.165

    score = min(1.0, score)
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        scenario_a_total=20,
        scenario_b_total=14,
        scenario_a_dead=11,
        scenario_b_dead=5,
        dead_ratio=2,
        buffering_reason="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
