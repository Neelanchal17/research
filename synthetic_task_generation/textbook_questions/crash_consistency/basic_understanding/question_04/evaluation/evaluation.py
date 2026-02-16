#!/usr/bin/env python3
"""
Evaluation script for: FSCK Directory Orphan Detection
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for directory orphan and dead block pointer understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying orphan directory issue with -S 5
    if re.search(r"(orphan|inode\s*4|directory.*orphan)", response_lower):
        score += 1.0  # Check for understanding dead block pointer issues
    if re.search(
        r"(dead\s*block|unallocat.*block|point.*block|invalid.*address)", response_lower
    ):
        score += 1.0  # Check for discussing detectability
    if re.search(r"(detect|bitmap|scan|check)", response_lower):
        score += 1.0  # Check for discussing fix strategies
    if re.search(r"(fix|repair|free|lost.*found|mark.*allocat)", response_lower):
        score += 1.0  # Check for understanding data loss implications
    if re.search(r"(data.*lost|recover|no\s*data|a:-1|contents)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ -S 5 creates an orphan directory inode 4 with no data block (a:-1), easy to fix by freeing it. -S 38 and -S 642 make directories point to dead/unallocated blocks. Detection involves checking data bitmap against inode addresses. Fix by marking block as allocated if data is valid, or clear and move to lost+found if data is lost. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
