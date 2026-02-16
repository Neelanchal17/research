#!/usr/bin/env python3
"""
Evaluation script for: FSCK Orphan File with No Data
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for orphan file repair understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying orphan inode
    if re.search(r"(orphan|inode\s*1|unreferenc)", response_lower):
        score += 1.0  # Check for understanding no data block (a:-1)
    if re.search(r"(no\s*data|a:-1|address.*-1|empty|no\s*block)", response_lower):
        score += 1.0  # Check for repair strategy - freeing the inode
    if re.search(r"(free.*inode|clear|deallocat|bitmap)", response_lower):
        score += 1.0  # Check for understanding zero data loss
    if re.search(r"(zero|no.*data.*loss|no.*loss|nothing.*lost)", response_lower):
        score += 1.0  # Check for mentioning lost+found or alternative handling
    if re.search(r"(lost.*found|simple|straightforward|easy)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ -S 15 creates orphan inode 1, a file with no data block (a:-1). Repair is simple: free the inode in the bitmap. Zero data loss since the file was empty - nothing to lose. If it had data, would need lost+found recovery. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
