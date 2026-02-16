#!/usr/bin/env python3
"""
Evaluation script for: AFS Predicting Server Callbacks
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding when AFS callbacks occur. Checks for key concepts that should appear in a correct answer."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding that callbacks happen on close
    if re.search(
        r"(close|flush).*(callback|trigger|send)", response_lower
    ) or re.search(r"(callback|trigger).*(close|flush)", response_lower):
        score += 1.0  # Check for understanding of modified/dirty files
    if re.search(r"(modif|dirty|written|changed)", response_lower):
        score += 1.0  # Check for understanding that other clients with cached copies receive callbacks
    if re.search(r"(other|another).*(client|cache)", response_lower) or re.search(
        r"(cache).*(other|another)", response_lower
    ):
        score += 1.0  # Check for understanding of invalidation
    if re.search(r"(invalidat|stale|notify|notif)", response_lower):
        score += 1.0  # Check for understanding that writing client doesn't get callback
    if (
        re.search(
            r"(writ|modif).*(client|same).*(not|doesn|no).*(callback|receiv)",
            response_lower,
        )
        or re.search(r"(not|doesn).*(own|itself|self).*(callback)", response_lower)
        or re.search(r"close.to.open", response_lower)
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Callbacks happen when a client closes a modified file. The server sends invalidation callbacks to other clients that have the file cached. The writing client does not receive a callback for its own write. This is AFS's close-to-open consistency model. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
