#!/usr/bin/env python3
"""
Evaluation script for: LFS Final State Prediction
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for LFS final state prediction.

    Trace of operations:
    Initial state (blocks 0-3):
    - Block 0: checkpoint -> 3
    - Block 1: root dir data
    - Block 2: root inode
    - Block 3: imap (inode 0 -> 2)

    After "create file /foo" (blocks 4-7):
    - Block 4: new root dir data with [foo, 1]
    - Block 5: new root inode
    - Block 6: /foo inode (type:reg, size:0, refs:1)
    - Block 7: imap (inode 0 -> 5, inode 1 -> 6)
    - checkpoint updated to -> 7

    After "write file /foo offset=0 size=2" (blocks 8-11):
    - Block 8: data block 1 for /foo
    - Block 9: data block 2 for /foo
    - Block 10: new /foo inode (type:reg, size:2, refs:1, ptrs: 8, 9)
    - Block 11: imap (inode 0 -> 5, inode 1 -> 10)
    - checkpoint updated to -> 11

    Expected answers:
    - Total blocks: 12 (blocks 0-11)
    - /foo size: 2
    - /foo data blocks: 2
    - Live blocks: 7 (0, 4, 5, 8, 9, 10, 11)
    - /foo inode block: 10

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
    foo_size = data.get("foo_size", -1)
    foo_data_blocks = data.get("foo_data_blocks", -1)
    live_blocks = data.get("live_blocks", -1)
    foo_inode_block = data.get("foo_inode_block", -1)

    # Expected values
    expected_total_blocks = 12
    expected_foo_size = 2
    expected_foo_data_blocks = 2
    expected_live_blocks = 7
    expected_foo_inode_block = 10

    score = 0.0

    # Each answer is worth 20%
    if total_blocks == expected_total_blocks:
        score += 0.20
    if foo_size == expected_foo_size:
        score += 0.20
    if foo_data_blocks == expected_foo_data_blocks:
        score += 0.20
    if live_blocks == expected_live_blocks:
        score += 0.20
    if foo_inode_block == expected_foo_inode_block:
        score += 0.20

    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        total_blocks=12,
        foo_size=2,
        foo_data_blocks=2,
        live_blocks=7,
        foo_inode_block=10
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
