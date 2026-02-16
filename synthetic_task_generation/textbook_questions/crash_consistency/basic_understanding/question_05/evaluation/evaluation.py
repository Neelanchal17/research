#!/usr/bin/env python3
"""
Evaluation script for: FSCK File Inode Pointing to Dead Block
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for dead block pointer understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying orphan issue with -S 6
    if re.search(r"(orphan|inode\s*14|unreferenc)", response_lower):
        score += 1.0  # Check for identifying dead block pointer with -S 13
    if re.search(
        r"(dead\s*block|inode\s*9|point.*block\s*5|unallocat)", response_lower
    ):
        score += 1.0  # Check for understanding differences between the two cases
    if re.search(r"(differ|orphan.*vs|referenc.*pointer|two\s*case)", response_lower):
        score += 1.0  # Check for discussing repair strategies
    if re.search(r"(repair|fix|free|truncat|mark.*allocat|bitmap)", response_lower):
        score += 1.0  # Check for understanding data loss implications
    if re.search(
        r"(data.*loss|lost|original.*data|preserv|consistency)", response_lower
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ -S 6 creates orphan inode 14 - unreferenced directory with no data. -S 13 makes inode 9 point to dead block 5 - an unallocated block. The difference is orphan vs valid inode with bad pointer. Repair by freeing orphan, or marking block allocated / truncating file. Original data may be lost if block was reused. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
