#!/usr/bin/env python3
"""
Evaluation script for: FSCK Orphan Directory with No Data
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for orphan directory and redundancy understanding."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identifying orphan directory
    if re.search(r"(orphan|inode\s*1|directory.*orphan|d.*a:-1)", response_lower):
        score += 1.0  # Check for understanding redundancy concept
    if re.search(r"(redundan|bitmap|multiple.*cop|verif)", response_lower):
        score += 1.0  # Check for mentioning bitmap vs directory scan comparison
    if re.search(
        r"(bitmap.*scan|scan.*bitmap|allocat.*referenc|mismatch)", response_lower
    ):
        score += 1.0  # Check for understanding source of truth
    if re.search(r"(source.*truth|trust.*director|actual.*reference)", response_lower):
        score += 1.0  # Check for repair strategy
    if re.search(r"(free|repair|updat.*bitmap|detect.*repair)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ -S 10 creates orphan directory inode 1 with no data (d a:-1). Redundancy exists between bitmap (shows allocated) and directory scan (no references). This mismatch enables detection. Trust directory entries as source of truth. Repair by freeing the inode and updating the bitmap. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
