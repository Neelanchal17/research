#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 1: Determining Trace Time Period
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for trace time period analysis. Checks for key values that should appear in a correct answer."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for correct duration (approximately 0.66 seconds or 660 ms)
    if re.search(
        r"(0\.6[56]|0\.66|660\s*m|less than.*second|sub.?second)", response_lower
    ):
        score += 1.0  # Check for correct year (2002)
    if re.search(r"2002", response):
        score += 1.0  # Check for correct month (October)
    if re.search(r"(october|oct)", response_lower):
        score += 1.0  # Check for correct day or date (16th or Wednesday)
    if re.search(r"(16|wednesday|wed)", response_lower):
        score += 1.0  # Check for mention of Unix timestamp conversion or epoch
    if re.search(r"(unix|epoch|timestamp|1034787600)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ The trace spans approximately 0.66 seconds. Converting Unix timestamp 1034787600: October 16, 2002 (Wednesday) """
    result = evaluate(test_response)
    print(f"Test result: {result}")
