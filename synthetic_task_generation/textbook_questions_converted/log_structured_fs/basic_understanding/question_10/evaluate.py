#!/usr/bin/env python3
"""
Evaluation script for: LFS Inode Allocation Policies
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
    Evaluate the response for LFS inode allocation policies.

    Scenario A (Sequential: inodes 1, 2, 3, 4, 5):
    - All in chunk 0 (inodes 0-15)
    - 1 imap chunk needed for files
    - CR entries: 1 (chunk 0) - but actually need to also count root inode which is in chunk 0
    - Total: 1 CR entry

    Scenario B (Random: inodes 17, 34, 51, 68, 85):
    - inode 17: chunk 1 (16-31)
    - inode 34: chunk 2 (32-47)
    - inode 51: chunk 3 (48-63)
    - inode 68: chunk 4 (64-79)
    - inode 85: chunk 5 (80-95)
    - 5 imap chunks needed for files
    - Plus chunk 0 for root inode
    - CR entries: 6 (chunks 0-5)

    Expected answers:
    - sequential_imap_chunks: 1 (all 5 files + root in chunk 0)
    - random_imap_chunks: 5 (one per file, each in different chunk)
    - sequential_cr_entries: 1
    - random_cr_entries: 6
    - better_locality: A (sequential)
    - true_statement: B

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

    sequential_imap_chunks = data.get("sequential_imap_chunks", -1)
    random_imap_chunks = data.get("random_imap_chunks", -1)
    sequential_cr_entries = data.get("sequential_cr_entries", -1)
    random_cr_entries = data.get("random_cr_entries", -1)
    better_locality = data.get("better_locality", "")
    true_statement = data.get("true_statement", "")

    # Expected values
    expected = {
        "sequential_imap_chunks": 1,
        "random_imap_chunks": 5,
        "sequential_cr_entries": 1,
        "random_cr_entries": 6,
        "better_locality": "A",
        "true_statement": "B"
    }

    score = 0.0

    # Each answer worth ~16.67%
    if sequential_imap_chunks == expected["sequential_imap_chunks"]:
        score += 0.167
    if random_imap_chunks == expected["random_imap_chunks"]:
        score += 0.167
    if sequential_cr_entries == expected["sequential_cr_entries"]:
        score += 0.167
    if random_cr_entries == expected["random_cr_entries"]:
        score += 0.167

    parsed_locality = extract_letter(better_locality) if better_locality else ""
    if parsed_locality == expected["better_locality"]:
        score += 0.166

    parsed_statement = extract_letter(true_statement) if true_statement else ""
    if parsed_statement == expected["true_statement"]:
        score += 0.166

    score = min(1.0, score)
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = Response_structure(
        sequential_imap_chunks=1,
        random_imap_chunks=5,
        sequential_cr_entries=1,
        random_cr_entries=6,
        better_locality="A",
        true_statement="B"
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
