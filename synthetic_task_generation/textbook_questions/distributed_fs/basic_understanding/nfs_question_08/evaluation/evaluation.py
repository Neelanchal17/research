#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Question 8: Additional Analysis Questions
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for suggested analysis questions. Checks for thoughtful, relevant question suggestions."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for cache-related questions
    if re.search(r"cach(e|ing)", response_lower):
        score += 1.0  # Check for performance/efficiency questions
    if re.search(r"(performance|efficien|throughput|bandwidth)", response_lower):
        score += 1.0  # Check for temporal/pattern analysis questions
    if re.search(r"(temporal|pattern|time|peak|trend)", response_lower):
        score += 1.0  # Check for error/failure analysis questions
    if re.search(r"(error|fail|status|issue)", response_lower):
        score += 1.0  # Check for workload characterization questions
    if re.search(r"(workload|application|characteriz|classif)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Cache effectiveness analysis. Performance and efficiency metrics. Temporal patterns and peak times. Error rate and failure analysis. Workload characterization. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
