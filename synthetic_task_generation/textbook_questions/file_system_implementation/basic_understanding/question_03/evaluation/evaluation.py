#!/usr/bin/env python3
"""
Evaluation script for: Limited Data Blocks
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding file system behavior with limited data blocks. Checks for understanding of which operations fail and what files remain."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # 4 key concepts # Check for understanding that empty files dominate
    if (
        re.search(r"empty.*file", response_lower)
        or re.search(r"file.*no.*data", response_lower)
        or re.search(r"creat.*succeed", response_lower)
    ):
        score += 1.0  # Check for understanding that mkdir fails (requires data block)
    if (
        re.search(r"mkdir.*fail", response_lower)
        or re.search(r"director.*fail", response_lower)
        or re.search(r"(mkdir|director).*data.*block", response_lower)
    ):
        score += 1.0  # Check for understanding that write fails (requires data block)
    if (
        re.search(r"write.*fail", response_lower)
        or re.search(r"append.*fail", response_lower)
        or re.search(r"(write|append).*data.*block", response_lower)
    ):
        score += 1.0  # Check for understanding the distinction between operations needing blocks vs not
    if (re.search(r"creat", response_lower) or re.search(r"link", response_lower)) and (
        re.search(r"succeed", response_lower)
        or re.search(r"(no|without).*data.*block", response_lower)
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ With limited data blocks, empty files dominate the file system. mkdir() fails because directories require a data block for . and .. entries. write/append operations fail because they need data blocks. creat() succeeds because it only needs an inode, no data block. link() also succeeds as it shares existing inodes. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
