#!/usr/bin/env python3
"""
Evaluation script for: FSCK Reference Count Corruption
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for reference count corruption understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying reference count issue
    if re.search(r"(ref.*count|refcnt|reference\s*count)", response_lower):
        score += 1.0  # Check for understanding it was decreased/set to 0
    if re.search(r"(decreas|0|zero|lower)", response_lower):
        score += 1.0  # Check for mentioning directory entries as source of truth
    if re.search(r"(directory\s*entr|count.*entr|travers|scan)", response_lower):
        score += 1.0  # Check for understanding the fix involves updating refcnt
    if re.search(r"(updat|fix|correct|set.*back|restor)", response_lower):
        score += 1.0  # Check for mentioning trust or source of truth concept
    if re.search(r"(trust|source.*truth|actual.*count|match)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ The corruption is that inode 3's reference count was decreased to 0. However, directory entries still point to it. To fix this, traverse all directories, count actual references, and update the refcnt to match. Trust the directory entries as the source of truth. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
