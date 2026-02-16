#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 5: Client Traffic Matrix
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for traffic matrix analysis. Checks for key observations about client distribution."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for identification of server
    if re.search(r"(server|30\.0801)", response_lower):
        score += 1.0  # Check for identification of multiple clients
    if re.search(r"(client|31\.|32\.|33\.)", response_lower):
        score += 1.0  # Check for counting or quantifying requests
    if re.search(r"(count|request|traffic|volume)", response_lower):
        score += 1.0  # Check for analysis of traffic balance/distribution
    if re.search(r"(balance|dominat|uneven|skew|distribut|majority)", response_lower):
        score += 1.0  # Check for conclusion about whether few machines dominate
    if re.search(r"(few|some|not even|unbalanc|dominat)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Server is 30.0801. Multiple clients detected: 31.0320, 32.03fe, 32.03fa. Traffic is not evenly balanced - a few clients dominate the requests. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
