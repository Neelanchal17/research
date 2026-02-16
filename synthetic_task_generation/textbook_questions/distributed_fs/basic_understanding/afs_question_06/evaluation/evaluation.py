#!/usr/bin/env python3
"""
Evaluation script for: AFS Write-Write Conflicts
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for AFS write-write conflict analysis. Checks for correct values and understanding of last-writer-wins."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for -S 011100 answer (final value = 1)
    if re.search(r"011100.*(final|result|value).*1", response_lower) or re.search(
        r"011100.*c(lient)?\s*0.*(win|last)", response_lower
    ):
        score += 1.0  # Check for -S 010011 answer (final value = 2)
    if re.search(r"010011.*(final|result|value).*2", response_lower) or re.search(
        r"010011.*c(lient)?\s*1.*(win|last)", response_lower
    ):
        score += (
            1.0  # Check for understanding of "last writer wins" or "last close wins"
        )
    if re.search(
        r"last.*(writ|close|flush).*(win|determin)", response_lower
    ) or re.search(r"(writ|close|flush).*last.*(win|determin)", response_lower):
        score += 1.0  # Check for understanding that close order matters
    if re.search(r"(close|flush).*(order|last|final)", response_lower) or re.search(
        r"(order|last|final).*(close|flush)", response_lower
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ For -S 011100: final value is 1 because client 0 closes last. For -S 010011: final value is 2 because client 1 closes last. The key is last writer wins - the client that flushes on close last determines the final value. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
