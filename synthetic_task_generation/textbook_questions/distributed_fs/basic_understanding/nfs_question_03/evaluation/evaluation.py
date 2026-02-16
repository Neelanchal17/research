#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 3: GETATTR Analysis and File Statistics
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for GETATTR analysis. Checks for key observations about file sizes, users, and attributes."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for file size analysis
    if re.search(r"(file\s*size|size\s*distribution|bytes|kb|mb)", response_lower):
        score += 1.0  # Check for user ID analysis
    if re.search(r"(user\s*id|uid|users?)", response_lower):
        score += 1.0  # Check for noting multiple users or user distribution
    if re.search(
        r"(multiple\s*user|several\s*user|different\s*user|distributed|spread)",
        response_lower,
    ):
        score += 1.0  # Check for mentioning hexadecimal encoding
    if re.search(r"(hex|hexadecimal|0x)", response_lower):
        score += (
            1.0  # Check for other GETATTR attributes (timestamps, permissions, etc.)
        )
    if re.search(
        r"(atime|mtime|ctime|timestamp|permission|mode|ftype|nlink)", response_lower
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ File sizes range from KB to MB, encoded in hexadecimal. Multiple users with different uid values access files. GETATTR also shows atime, mtime, and permissions. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
