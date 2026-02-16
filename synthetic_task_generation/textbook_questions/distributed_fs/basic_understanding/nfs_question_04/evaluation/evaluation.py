#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 4: Sequential vs Random Access Patterns
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for access pattern analysis. Checks for key observations about sequential vs random access."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for mention of sequential access
    if re.search(r"sequential", response_lower):
        score += 1.0  # Check for mention of random access
    if re.search(r"random", response_lower):
        score += 1.0  # Check for analysis of offset field
    if re.search(r"offset|off\b", response_lower):
        score += 1.0  # Check for file handle grouping or per-file analysis
    if re.search(r"(file\s*handle|fh\b|per.?file|same\s*file|group)", response_lower):
        score += 1.0  # Check for understanding of how to determine pattern (offset + count relationship)
    if re.search(r"(count|increment|contiguous|consecutive)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Sequential access is when offsets increment by count. Random access shows non-contiguous offsets. Grouping by file handle reveals the pattern. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
