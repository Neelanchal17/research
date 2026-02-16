#!/usr/bin/env python3
"""
Evaluation script for: AFS Predicting Client Read Values
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for AFS read value prediction understanding. Checks for key concepts that should appear in a correct answer."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding of initial file values
    if re.search(r"(initial|start|begin).*(value|0|1)", response_lower) or re.search(
        r"file.*(a|'a').*0", response_lower
    ):
        score += 1.0  # Check for understanding of caching behavior
    if re.search(r"(cache|cached|caching)", response_lower):
        score += 1.0  # Check for understanding of callbacks/invalidation
    if re.search(r"(callback|invalidat)", response_lower):
        score += 1.0  # Check for understanding of close behavior (flush to server)
    if re.search(r"(close|flush).*(server|write|update)", response_lower) or re.search(
        r"(server|write|update).*(close|flush)", response_lower
    ):
        score += 1.0  # Check for understanding of scheduling/interleaving effects
    if re.search(r"(schedul|interleav|order|sequence)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Files start with initial values 0, 1, etc. Clients cache files on open. When a file is closed after writing, the server triggers callbacks to invalidate other clients' caches. The scheduling order determines what values clients read. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
