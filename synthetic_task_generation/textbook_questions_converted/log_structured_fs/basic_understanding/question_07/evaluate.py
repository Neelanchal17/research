#!/usr/bin/env python3
"""
Evaluation script for: LFS File Size and Sparse Files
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
    Evaluate the response for LFS file size and sparse files.

    Scenario A (write at offset=0, size=1):
    - /foo size = 0 + 1 = 1 block
    - Data blocks on disk = 1
    - Holes = 0 (no gaps within extent)

    Scenario B (write at offset=7, size=1):
    - /bar size = 7 + 1 = 8 blocks
    - Data blocks on disk = 1
    - Holes = 7 (offsets 0-6 are empty within the file's extent)

    Correct statement: C (logical size can be larger than physical storage)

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

    foo_size = data.get("foo_size", -1)
    bar_size = data.get("bar_size", -1)
    foo_data_blocks = data.get("foo_data_blocks", -1)
    bar_data_blocks = data.get("bar_data_blocks", -1)
    foo_holes = data.get("foo_holes", -1)
    bar_holes = data.get("bar_holes", -1)
    sparse_statement = data.get("sparse_statement", "")

    # Expected values
    expected_foo_size = 1
    expected_bar_size = 8
    expected_foo_data = 1
    expected_bar_data = 1
    expected_foo_holes = 0
    expected_bar_holes = 7
    expected_statement = "C"

    score = 0.0

    # Each answer worth ~14.3%
    if foo_size == expected_foo_size:
        score += 0.143
    if bar_size == expected_bar_size:
        score += 0.143
    if foo_data_blocks == expected_foo_data:
        score += 0.143
    if bar_data_blocks == expected_bar_data:
        score += 0.143
    if foo_holes == expected_foo_holes:
        score += 0.143
    if bar_holes == expected_bar_holes:
        score += 0.143

    parsed_statement = extract_letter(sparse_statement) if sparse_statement else ""
    if parsed_statement == expected_statement:
        score += 0.142

    score = min(1.0, score)
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        foo_size=1,
        bar_size=8,
        foo_data_blocks=1,
        bar_data_blocks=1,
        foo_holes=0,
        bar_holes=7,
        sparse_statement="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
