#!/usr/bin/env python3
"""
Evaluation script for: LFS Disk Updates Per Operation
"""

import re
import json


def extract_letter(response: str) -> str:
    """Extract a single letter answer (A, B, C, or D) from response."""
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


def evaluate(response: str) -> dict:
    """
    Evaluate the response for LFS disk updates per operation.

    Expected answers:
    - File create (/foo): 4 blocks
      (new root dir data, new root inode, new file inode, new imap chunk)
    - File write (2 blocks): 4 blocks
      (2 data blocks, new file inode, new imap chunk)
    - Dir create (/bar): 5 blocks
      (new root dir data, new root inode, new dir data with . and .., new dir inode, new imap chunk)
    - Most blocks: C (directory creation writes 5 blocks)
    """

    try:
        data = json.loads(response)
        file_create = data.get("file_create_blocks", -1)
        file_write = data.get("file_write_blocks", -1)
        dir_create = data.get("dir_create_blocks", -1)
        most_blocks = data.get("most_blocks_answer", "")
    except (json.JSONDecodeError, TypeError):
        file_create = -1
        file_write = -1
        dir_create = -1
        most_blocks = ""

    # Expected values
    expected_file_create = 4
    expected_file_write = 4
    expected_dir_create = 5
    expected_most_blocks = "C"

    score = 0.0

    # Check file create blocks (25%)
    if file_create == expected_file_create:
        score += 0.25

    # Check file write blocks (25%)
    if file_write == expected_file_write:
        score += 0.25

    # Check dir create blocks (25%)
    if dir_create == expected_dir_create:
        score += 0.25

    # Check most blocks answer (25%)
    parsed_most = extract_letter(most_blocks) if most_blocks else ""
    if parsed_most == expected_most_blocks:
        score += 0.25

    return {"score": score}


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = json.dumps({
        "file_create_blocks": 4,
        "file_write_blocks": 4,
        "dir_create_blocks": 5,
        "most_blocks_answer": "C"
    })
    result = evaluate(test_response)
    print(f"Test result: {result}")
