#!/usr/bin/env python3
"""
Evaluation script for: FSCK Inode Type Corruption
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for inode type corruption understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying type corruption
    if re.search(r"(type.*corrupt|type.*chang|file.*dir|dir.*file)", response_lower):
        score += 1.0  # Check for understanding both cases
    if re.search(r"(inode\s*12|inode\s*6|s.*16|s.*20)", response_lower):
        score += 1.0  # Check for data block content analysis approach
    if re.search(
        r"(data.*block|content|examin|pars|\..*\.\.|directory.*entr)", response_lower
    ):
        score += 1.0  # Check for understanding detection methods
    if re.search(r"(detect|valid.*director|structure|format)", response_lower):
        score += 1.0  # Check for repair strategies
    if re.search(r"(repair|restor|fix|correct.*type|chang.*back)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ -S 16 changes inode 12 type from file to dir. -S 20 changes inode 6 type from dir to file. Detection: examine data block contents - directory blocks have . and .. entries. For inode 6, block 4 contains valid directory structure, so restore type to 'd'. Repair by checking content format and restoring correct type. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
