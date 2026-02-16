#!/usr/bin/env python3
"""
Evaluation script for: AFS Predicting Cache State
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding AFS cache state. Checks for key concepts that should appear in a correct answer."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding of valid/invalid state
    if re.search(r"(valid|invalid|v\s*=\s*[01])", response_lower):
        score += 1.0  # Check for understanding of dirty state
    if re.search(r"(dirty|d\s*=\s*[01]|modif)", response_lower):
        score += 1.0  # Check for understanding of reference count
    if re.search(r"(ref.*count|refcnt|r\s*=|reference)", response_lower):
        score += 1.0  # Check for understanding of open/close behavior
    if re.search(r"(open|close).*(cache|state|fetch)", response_lower):
        score += 1.0  # Check for understanding of flush on close
    if re.search(
        r"(flush|write.*back|push).*(close|server)", response_lower
    ) or re.search(r"(close).*(flush|write.*back|push|server)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Cache state includes valid (v), dirty (d), and refcnt (r) fields. On open, file is fetched and cached with v=1, d=0, r=1. On write, d=1 (dirty). On close, if dirty, flush to server. Reference count tracks open file descriptors. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
