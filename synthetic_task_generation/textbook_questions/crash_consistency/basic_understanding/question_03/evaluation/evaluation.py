#!/usr/bin/env python3
"""
Evaluation script for: FSCK Orphan Inode Corruption
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for orphan inode understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying orphan inode issue
    if re.search(
        r"(orphan|unreferenc|no.*directory.*entry|unreachable)", response_lower
    ):
        score += 1.0  # Check for understanding inode is allocated but not referenced
    if re.search(
        r"(allocat.*not.*referenc|allocat.*unreferenc|bitmap.*entry)", response_lower
    ):
        score += 1.0  # Check for mentioning the inode number or file type
    if re.search(r"(inode\s*11|inode\s*0|file|type\s*f)", response_lower):
        score += 1.0  # Check for discussing fix strategies
    if re.search(r"(lost.*found|free|delet|scan|travers)", response_lower):
        score += 1.0  # Check for understanding differences between cases
    if re.search(r"(different|dead\s*block|point.*block|address)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ -S 3 creates an orphan inode 11 - allocated but no directory entry references it. -S 19 is different - it corrupts inode 0 to point to a dead block. Orphans are detected by scanning directories and comparing with the inode bitmap. Fix by freeing unreferenced inodes or moving to lost+found if they have data. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
