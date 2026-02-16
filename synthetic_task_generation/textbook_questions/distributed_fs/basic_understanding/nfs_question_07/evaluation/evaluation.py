#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 7: Detecting Request Retries
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for retry detection analysis. Checks for key observations about identifying retries."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding of retry concept
    if re.search(r"(retry|retrie|retransmit|duplicate|resend)", response_lower):
        score += 1.0  # Check for XID-based detection method
    if re.search(r"(xid|transaction\s*id|request\s*id|unique\s*id)", response_lower):
        score += 1.0  # Check for analysis of duplicate XIDs
    if re.search(r"(duplicate|same\s*xid|multiple|repeat|identical)", response_lower):
        score += 1.0  # Check for mention of lost/dropped packets or timeouts
    if re.search(r"(lost|drop|timeout|missing|no.*reply)", response_lower):
        score += 1.0  # Check for conclusion about presence/absence of retries
    if re.search(r"(evidence|found|no.*retr|rare|infrequent)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Retries can be detected by looking for duplicate XIDs. When a request is lost or times out, the client resends with same XID. No evidence of retries found in this short trace. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
