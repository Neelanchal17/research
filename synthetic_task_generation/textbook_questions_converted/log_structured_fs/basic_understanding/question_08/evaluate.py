#!/usr/bin/env python3
"""
Evaluation script for: LFS File Creation vs Directory Creation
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
    Evaluate the response for file vs directory creation.

    File creation writes 4 blocks:
    - New root directory data block (with /foo entry)
    - New root inode
    - New file inode (type:reg, size:0, refs:1)
    - New imap chunk

    Directory creation writes 5 blocks:
    - New root directory data block (with /bar entry)
    - New root inode (refs incremented to 3)
    - New directory data block (with [.,1] [..,0] entries)
    - New directory inode (type:dir, size:1, refs:2)
    - New imap chunk

    Expected answers:
    - file_create_blocks: 4
    - dir_create_blocks: 5
    - file_refs: 1
    - dir_refs: 2
    - root_refs_after_dir: 3 (incremented because of ".." entry)
    - root_refs_after_file: 2 (unchanged)
    - more_blocks_reason: B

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

    file_create_blocks = data.get("file_create_blocks", -1)
    dir_create_blocks = data.get("dir_create_blocks", -1)
    file_refs = data.get("file_refs", -1)
    dir_refs = data.get("dir_refs", -1)
    root_refs_after_dir = data.get("root_refs_after_dir", -1)
    root_refs_after_file = data.get("root_refs_after_file", -1)
    more_blocks_reason = data.get("more_blocks_reason", "")

    # Expected values
    expected = {
        "file_create_blocks": 4,
        "dir_create_blocks": 5,
        "file_refs": 1,
        "dir_refs": 2,
        "root_refs_after_dir": 3,
        "root_refs_after_file": 2,
        "more_blocks_reason": "B"
    }

    score = 0.0

    # Each answer worth ~14.3%
    if file_create_blocks == expected["file_create_blocks"]:
        score += 0.143
    if dir_create_blocks == expected["dir_create_blocks"]:
        score += 0.143
    if file_refs == expected["file_refs"]:
        score += 0.143
    if dir_refs == expected["dir_refs"]:
        score += 0.143
    if root_refs_after_dir == expected["root_refs_after_dir"]:
        score += 0.143
    if root_refs_after_file == expected["root_refs_after_file"]:
        score += 0.143

    parsed_reason = extract_letter(more_blocks_reason) if more_blocks_reason else ""
    if parsed_reason == expected["more_blocks_reason"]:
        score += 0.142

    score = min(1.0, score)
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        file_create_blocks=4,
        dir_create_blocks=5,
        file_refs=1,
        dir_refs=2,
        root_refs_after_dir=3,
        root_refs_after_file=2,
        more_blocks_reason="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
