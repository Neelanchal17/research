#!/usr/bin/env python3
"""
Evaluation script for: LFS Multiple Writes and Block Liveness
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
    Evaluate the response for LFS multiple writes analysis.

    Block trace:
    Initial (0-3): checkpoint, root dir, root inode, imap

    After create /foo (4-7):
    - Block 4: new root dir data
    - Block 5: new root inode
    - Block 6: /foo inode (size=0)
    - Block 7: imap

    After write offset=0 size=1 (8-10):
    - Block 8: data block
    - Block 9: /foo inode (size=1)
    - Block 10: imap

    After write offset=1 size=1 (11-13):
    - Block 11: data block
    - Block 12: /foo inode (size=2)
    - Block 13: imap

    After write offset=2 size=1 (14-16):
    - Block 14: data block
    - Block 15: /foo inode (size=3)
    - Block 16: imap

    After write offset=3 size=1 (17-19):
    - Block 17: data block
    - Block 18: /foo inode (size=4)
    - Block 19: imap

    Total: 20 blocks (0-19)

    Live blocks (9): 0, 4, 5, 8, 11, 14, 17, 18, 19
    Dead blocks (11): 1, 2, 3, 6, 7, 9, 10, 12, 13, 15, 16
    Dead inodes (4): 6, 9, 12, 15
    Dead imaps (5): 3, 7, 10, 13, 16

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

    total_blocks = data.get("total_blocks", -1)
    live_blocks = data.get("live_blocks", -1)
    dead_blocks = data.get("dead_blocks", -1)
    dead_inode_blocks = data.get("dead_inode_blocks", -1)
    dead_imap_blocks = data.get("dead_imap_blocks", -1)
    gc_statement = data.get("gc_statement", "")

    # Expected values
    expected_total = 20
    expected_live = 9
    expected_dead = 11
    expected_dead_inodes = 4
    expected_dead_imaps = 5
    expected_gc_answer = "B"

    score = 0.0

    # Each answer worth ~16.67%
    if total_blocks == expected_total:
        score += 0.167
    if live_blocks == expected_live:
        score += 0.167
    if dead_blocks == expected_dead:
        score += 0.167
    if dead_inode_blocks == expected_dead_inodes:
        score += 0.167
    if dead_imap_blocks == expected_dead_imaps:
        score += 0.167

    parsed_gc = extract_letter(gc_statement) if gc_statement else ""
    if parsed_gc == expected_gc_answer:
        score += 0.165

    score = min(1.0, score)
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        total_blocks=20,
        live_blocks=9,
        dead_blocks=11,
        dead_inode_blocks=4,
        dead_imap_blocks=5,
        gc_statement="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
