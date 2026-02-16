#!/usr/bin/env python3
"""
Evaluation script for: AFS Specific Schedule Analysis
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for AFS schedule analysis. Checks for correct values for each schedule."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for -S 01 answer (reads 0)
    if re.search(
        r"(-s\s*01|01.*schedul|alternat).*(read|value|result).*0", response_lower
    ) or re.search(r"01.*(0|zero)", response_lower):
        score += 1.0  # Check for -S 100011 answer (reads 1)
    if re.search(r"100011.*(read|value|result).*1", response_lower) or re.search(
        r"100011.*1", response_lower
    ):
        score += 1.0  # Check for -S 011100 answer (reads 0)
    if re.search(r"011100.*(read|value|result).*0", response_lower) or re.search(
        r"011100.*0", response_lower
    ):
        score += 1.0  # Check for key insight about open-close timing
    if re.search(r"open.*(before|after).*(close|flush)", response_lower) or re.search(
        r"(close|flush).*(before|after).*open", response_lower
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ For -S 01 (alternating): c1 reads 0 because c1 opens before c0 closes. For -S 100011: c1 reads 1 because c0 closes first. For -S 011100: c1 reads 0 because c1 reads before c0 even writes. Key: c1 reads 1 only if open happens after c0's close. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
