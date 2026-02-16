#!/usr/bin/env python3
"""
Evaluation script for: LFS Hard Links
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
    Evaluate the response for LFS hard links.

    After operations:
    - create /foo: inode 1 created, refs=1
    - link /foo /bar: inode 1 refs=2
    - link /foo /baz: inode 1 refs=3

    Expected answers:
    - inode_count: 1 (only one file inode, inode 1)
    - refs_count: 3 (/foo, /bar, /baz)
    - valid_pathnames: 3
    - refs_after_delete: 2 (refs decremented by 1)
    - data_accessible: A (yes, through /bar and /baz)
    - blocks_per_link: 4 (new dir data, new dir inode, new file inode with updated refs, new imap)
    - hardlink_statement: C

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

    inode_count = data.get("inode_count", -1)
    refs_count = data.get("refs_count", -1)
    valid_pathnames = data.get("valid_pathnames", -1)
    refs_after_delete = data.get("refs_after_delete", -1)
    data_accessible = data.get("data_accessible", "")
    blocks_per_link = data.get("blocks_per_link", -1)
    hardlink_statement = data.get("hardlink_statement", "")

    # Expected values
    expected = {
        "inode_count": 1,
        "refs_count": 3,
        "valid_pathnames": 3,
        "refs_after_delete": 2,
        "data_accessible": "A",
        "blocks_per_link": 4,
        "hardlink_statement": "C"
    }

    score = 0.0

    # Each answer worth ~14.3%
    if inode_count == expected["inode_count"]:
        score += 0.143
    if refs_count == expected["refs_count"]:
        score += 0.143
    if valid_pathnames == expected["valid_pathnames"]:
        score += 0.143
    if refs_after_delete == expected["refs_after_delete"]:
        score += 0.143

    parsed_accessible = extract_letter(data_accessible) if data_accessible else ""
    if parsed_accessible == expected["data_accessible"]:
        score += 0.143

    if blocks_per_link == expected["blocks_per_link"]:
        score += 0.143

    parsed_statement = extract_letter(hardlink_statement) if hardlink_statement else ""
    if parsed_statement == expected["hardlink_statement"]:
        score += 0.142

    score = min(1.0, score)
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        inode_count=1,
        refs_count=3,
        valid_pathnames=3,
        refs_after_delete=2,
        data_accessible="A",
        blocks_per_link=4,
        hardlink_statement="C"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
