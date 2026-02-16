#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 6: Request/Reply Latency Distribution
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for latency distribution analysis. Checks for key observations about latency statistics."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for methodology of matching request/reply
    if re.search(r"(xid|match|pair|request.*reply|reply.*request)", response_lower):
        score += 1.0  # Check for minimum latency analysis
    if re.search(r"(minimum|min|smallest|lowest)", response_lower):
        score += 1.0  # Check for maximum latency analysis
    if re.search(r"(maximum|max|largest|highest)", response_lower):
        score += 1.0  # Check for average/mean latency analysis
    if re.search(r"(average|mean|typical)", response_lower):
        score += 1.0  # Check for distribution description (skew, cluster, tail, etc.)
    if re.search(r"(distribution|skew|cluster|tail|histogram|plot)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Match requests and replies by XID. Minimum latency: 0.5ms, Maximum: 50ms, Average: 2ms. Distribution is right-skewed with a long tail. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
