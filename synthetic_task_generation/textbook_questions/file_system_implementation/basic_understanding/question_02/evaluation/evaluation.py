#!/usr/bin/env python3
"""
Evaluation script for: Understanding Allocation Algorithms
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of allocation algorithms. Checks for key concepts about first-fit allocation and block preferences."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # 4 key concepts # Check for understanding of first-fit or sequential allocation
    if re.search(
        r"(first[- ]?fit|sequential|linear|lowest|first.*free)", response_lower
    ):
        score += 1.0  # Check for understanding that lower-numbered blocks are preferred
    if re.search(
        r"(lower|earliest|first|smallest|beginning|start)", response_lower
    ) and re.search(r"(number|index|block|inode)", response_lower):
        score += 1.0  # Check for mentioning both inode and data block allocation
    if re.search(r"inode", response_lower) and re.search(
        r"(data.*block|block)", response_lower
    ):
        score += 1.0  # Check for understanding implications (fragmentation, locality, or efficiency)
    if re.search(r"(fragment|locality|efficien|simple|reuse|freed)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Both inode and data block allocation use a first-fit algorithm. The allocator prefers lower-numbered blocks, always allocating the first free slot found when scanning from the beginning. This simple approach can lead to fragmentation over time. When blocks are freed, they are reused by subsequent allocations. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
