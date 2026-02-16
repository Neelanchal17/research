#!/usr/bin/env python3
"""
Evaluation script for: LFS Checkpoint Region and Crash Recovery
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
    Evaluate the response for LFS checkpoint and crash recovery.

    Scenario analysis:
    - Checkpoint at 0:00 reflects initial state (no /foo or /bar)
    - /foo created at 0:05 (after checkpoint)
    - /bar created at 0:10 (after checkpoint)
    - Write to /foo at 0:15 (after checkpoint)
    - Crash at 0:20 (before next checkpoint at 0:30)

    Expected answers:
    - visible_files: D (neither /foo nor /bar, as checkpoint was at 0:00)
    - lost_creations: 2 (/foo and /bar)
    - foo_data_status: C (on disk but not reachable until roll-forward)
    - rollforward_purpose: B (replay log to find post-checkpoint updates)
    - frequent_checkpoint: B (less data loss)
    - infrequent_reason: A (reduce writes to fixed location)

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

    visible_files = data.get("visible_files", "")
    lost_creations = data.get("lost_creations", -1)
    foo_data_status = data.get("foo_data_status", "")
    rollforward_purpose = data.get("rollforward_purpose", "")
    frequent_checkpoint = data.get("frequent_checkpoint", "")
    infrequent_reason = data.get("infrequent_reason", "")

    # Expected values
    expected = {
        "visible_files": "D",
        "lost_creations": 2,
        "foo_data_status": "C",
        "rollforward_purpose": "B",
        "frequent_checkpoint": "B",
        "infrequent_reason": "A"
    }

    score = 0.0

    # Each answer worth ~16.67%
    parsed_visible = extract_letter(visible_files) if visible_files else ""
    if parsed_visible == expected["visible_files"]:
        score += 0.167

    if lost_creations == expected["lost_creations"]:
        score += 0.167

    parsed_status = extract_letter(foo_data_status) if foo_data_status else ""
    if parsed_status == expected["foo_data_status"]:
        score += 0.167

    parsed_rollforward = extract_letter(rollforward_purpose) if rollforward_purpose else ""
    if parsed_rollforward == expected["rollforward_purpose"]:
        score += 0.167

    parsed_frequent = extract_letter(frequent_checkpoint) if frequent_checkpoint else ""
    if parsed_frequent == expected["frequent_checkpoint"]:
        score += 0.166

    parsed_reason = extract_letter(infrequent_reason) if infrequent_reason else ""
    if parsed_reason == expected["infrequent_reason"]:
        score += 0.166

    score = min(1.0, score)
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        visible_files="D",
        lost_creations=2,
        foo_data_status="C",
        rollforward_purpose="B",
        frequent_checkpoint="B",
        infrequent_reason="A"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
