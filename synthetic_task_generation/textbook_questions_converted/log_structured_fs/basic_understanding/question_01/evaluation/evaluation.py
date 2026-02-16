#!/usr/bin/env python3
"""
Evaluation script for: LFS Block Liveness Analysis
"""

import re
import json


def normalize_block_list(block_str: str) -> list:
    """Parse a comma-separated list of block numbers."""
    if not block_str:
        return []
    blocks = []
    for part in block_str.replace(" ", "").split(","):
        try:
            blocks.append(int(part))
        except ValueError:
            continue
    return sorted(blocks)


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
    Evaluate the response for LFS block liveness analysis.

    Expected answers:
    - Live blocks: 0 (checkpoint), 4, 5, 6, 8 = 5 live blocks
    - Dead blocks: 1, 2, 3, 7 = 4 dead blocks
    - Dead block list: "1,2,3,7"
    - Operation: A (Created a file /foo)

    Analysis:
    - Block 0: checkpoint region - always LIVE
    - Block 8: imap pointed to by checkpoint - LIVE
    - Block 8 says inode 0 -> block 5, inode 1 -> block 6
    - Block 5: root inode (type:dir) - LIVE
    - Block 6: /foo inode (type:reg) - LIVE
    - Block 5 points to block 4 for directory data
    - Block 4: root directory data - LIVE
    - Blocks 1, 2, 3, 7: old versions, not reachable from checkpoint - DEAD
    """

    try:
        data = json.loads(response)
        live_count = data.get("live_block_count", -1)
        dead_count = data.get("dead_block_count", -1)
        dead_blocks_str = data.get("dead_blocks", "")
        operation = data.get("operation_answer", "")
    except (json.JSONDecodeError, TypeError):
        # Try to parse as plain text
        live_count = -1
        dead_count = -1
        dead_blocks_str = ""
        operation = ""

        lines = response.strip().split('\n')
        for line in lines:
            if 'live' in line.lower() and 'count' in line.lower():
                match = re.search(r'\d+', line)
                if match:
                    live_count = int(match.group())
            elif 'dead' in line.lower() and 'count' in line.lower():
                match = re.search(r'\d+', line)
                if match:
                    dead_count = int(match.group())
            elif 'dead' in line.lower() and 'block' in line.lower():
                match = re.search(r'[\d,\s]+', line)
                if match:
                    dead_blocks_str = match.group()
            elif 'operation' in line.lower():
                operation = extract_letter(line)

    # Expected values
    expected_live_count = 5
    expected_dead_count = 4
    expected_dead_blocks = [1, 2, 3, 7]
    expected_operation = "A"

    score = 0.0

    # Check live count (25%)
    if live_count == expected_live_count:
        score += 0.25

    # Check dead count (25%)
    if dead_count == expected_dead_count:
        score += 0.25

    # Check dead blocks list (25%)
    parsed_dead_blocks = normalize_block_list(dead_blocks_str)
    if parsed_dead_blocks == expected_dead_blocks:
        score += 0.25

    # Check operation answer (25%)
    parsed_operation = extract_letter(operation) if operation else ""
    if parsed_operation == expected_operation:
        score += 0.25

    return {"score": score}


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = json.dumps({
        "live_block_count": 5,
        "dead_block_count": 4,
        "dead_blocks": "1,2,3,7",
        "operation_answer": "A"
    })
    result = evaluate(test_response)
    print(f"Test result: {result}")
