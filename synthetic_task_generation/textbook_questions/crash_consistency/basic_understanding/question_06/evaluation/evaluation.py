#!/usr/bin/env python3
"""
Evaluation script for: FSCK Directory Entry Name Corruption
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for directory name corruption understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying name corruption
    if re.search(
        r"(name.*corrupt|name.*chang|entry.*alter|\'l\'.*\'i\')", response_lower
    ):
        score += 1.0  # Check for understanding inode pointer is correct
    if re.search(
        r"(inode.*correct|pointer.*valid|inode\s*6|trust.*inode)", response_lower
    ):
        score += 1.0  # Check for understanding names cannot be recovered
    if re.search(
        r"(cannot.*recover|name.*lost|no.*redundan|single.*point)", response_lower
    ):
        score += 1.0  # Check for discussing what to trust
    if re.search(r"(trust|structural|integrity)", response_lower):
        score += 1.0  # Check for repair strategies
    if re.search(r"(repair|renam|recover|manual|backup|generic)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ The name was corrupted from 'l' to 'i', but inode 6 pointer is still correct. Trust the inode pointer for structural integrity. Cannot recover the original name - no redundancy for file names. Repair by renaming to generic name or flagging for manual review. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
