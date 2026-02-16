#!/usr/bin/env python3
"""
Evaluation script for: Computing Basic Checksums
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for checksum calculations. Checks for correct additive, XOR, and Fletcher checksum values."""
    response_lower = response.lower()
    score = 0.0
    max_score = 3.0
    # 3 checksum types # Check for correct additive checksum (219)
    if re.search(r"(additive|add).*219|219.*additive", response_lower) or re.search(
        r"\b219\b", response
    ):
        score += 1.0  # Check for correct XOR checksum (167)
    if re.search(r"(xor).*167|167.*xor", response_lower) or re.search(
        r"\b167\b", response
    ):
        score += 1.0  # Check for correct Fletcher checksum (221, 89)
    if re.search(r"(fletcher|221.*89|89.*221|\(221,\s*89\))", response_lower) or (
        re.search(r"\b221\b", response) and re.search(r"\b89\b", response)
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = (
        """ Additive checksum: 219 XOR checksum: 167 Fletcher checksum: (221, 89) """
    )
    result = evaluate(test_response)
    print(f"Test result: {result}")
