#!/usr/bin/env python3
"""
Evaluation script for: AFS Workload Analysis with Random Scheduling
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for AFS workload analysis. Checks for key concepts that should appear in a correct answer."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding that two values are possible (0 and 1)
    if (
        re.search(r"(0|zero).*(1|one)", response_lower)
        or re.search(r"(1|one).*(0|zero)", response_lower)
        or re.search(r"(either|both|two).*(value|outcome)", response_lower)
    ):
        score += 1.0  # Check for understanding of interleaving
    if re.search(r"(interleav|schedul|order)", response_lower):
        score += 1.0  # Check for understanding that close/flush timing matters
    if re.search(r"(close|flush).*(before|after)", response_lower) or re.search(
        r"(before|after).*(close|flush)", response_lower
    ):
        score += 1.0  # Check for counting interleavings (20 total, 10 each)
    if re.search(r"(20|ten.*ten|10.*10)", response_lower) or re.search(
        r"(half|equal|50)", response_lower
    ):
        score += 1.0  # Check for understanding of open timing relative to close
    if re.search(r"open.*(before|after).*(close|flush)", response_lower) or re.search(
        r"(before|after).*open", response_lower
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Client 1 can read either 0 or 1 depending on the interleaving. If c1 opens before c0 closes, it reads 0. If c1 opens after c0 closes, it reads 1. Of the 20 total interleavings, 10 result in reading 0 and 10 in reading 1. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
