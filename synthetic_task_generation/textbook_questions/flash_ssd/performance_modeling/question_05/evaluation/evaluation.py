#!/usr/bin/env python3
"""
Evaluation script for: Log-Structured vs Direct SSD Comparison
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth 0.2) key_concepts = [ (["direct", "-t direct", "naive"], "Understanding of direct approach"), (["erase", "every write", "each write", "block erase"], "Understanding that direct erases on every write"), (["log-structured", "log structured", "sequential", "append"], "Understanding of log-structured approach"), (["faster", "better", "efficient", "10x", "100x", "dramatically"], "Understanding of performance difference"), (["read", "rewrite", "valid page", "amplification"], "Understanding of extra operations in direct approach"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 0.2 feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """The direct approach is much worse because it erases the block on every write. Log-structured is 10-100x faster as it writes sequentially and only erases when needed."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
