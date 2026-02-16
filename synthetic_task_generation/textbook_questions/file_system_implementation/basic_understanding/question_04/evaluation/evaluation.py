#!/usr/bin/env python3
"""
Evaluation script for: Limited Inodes
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding file system behavior with limited inodes. Checks for understanding of which operations succeed/fail and final state."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # 4 key concepts # Check for understanding that creat/mkdir fails (requires new inode)
    if (
        re.search(r"creat.*fail", response_lower)
        or re.search(r"mkdir.*fail", response_lower)
        or re.search(r"(creat|mkdir).*inode", response_lower)
    ):
        score += 1.0  # Check for understanding that link succeeds (shares inode)
    if (
        re.search(r"link.*succeed", response_lower)
        or re.search(r"link.*share", response_lower)
        or re.search(r"hard.*link", response_lower)
        or re.search(r"link.*no.*new.*inode", response_lower)
    ):
        score += 1.0  # Check for understanding of reference count or inode sharing
    if (
        re.search(r"ref.*cnt|refcnt|reference.*count", response_lower)
        or re.search(r"share.*inode", response_lower)
        or re.search(r"same.*inode", response_lower)
    ):
        score += 1.0  # Check for understanding of final state (few files, many links possible)
    if (
        re.search(r"(one|single|few).*file", response_lower)
        or re.search(r"many.*link", response_lower)
        or re.search(r"data.*block.*unused", response_lower)
        or re.search(r"constrain.*inode", response_lower)
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ With limited inodes, creat() and mkdir() fail because they require new inodes. link() succeeds because it shares an existing inode and only increments refcnt. The final state has one file with potentially many hard links to the same inode. Many data blocks remain unused because we're constrained by inodes, not blocks. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
