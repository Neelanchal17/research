#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 2: Operation Type Distribution
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for operation type distribution analysis. Checks for key observations that should appear in a correct answer."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identification of read operations
    if re.search(r"read", response_lower):
        score += 1.0  # Check for identification of write operations
    if re.search(r"write", response_lower):
        score += 1.0  # Check for identification of getattr operations
    if re.search(r"getattr", response_lower):
        score += 1.0  # Check for noting that read is most frequent or dominant
    if re.search(
        r"(read.*(most|dominant|frequent|major)|most.*read|read.?heavy)", response_lower
    ):
        score += 1.0  # Check for conclusion about NFS reputation (read-heavy)
    if re.search(
        r"(reputation|read.?heavy|read.?dominated|confirms|lives up)", response_lower
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Read operations are most frequent at 400+. Write operations are second at 100+. Getattr operations are third. This confirms NFS's reputation as read-heavy. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
