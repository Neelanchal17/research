#!/usr/bin/env python3
"""
Evaluation script for: Read Failures in SSD Simulation
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth 0.2) key_concepts = [ (["-r 20", "-r", "read_fail", "read fail"], "Understanding of -r flag purpose"), (["20%", "20 percent", "percent", "percentage"], "Understanding of percentage parameter"), (["uninitialized", "not written", "invalid read", "fail"], "Understanding of read failure cause"), (["random", "any address", "target"], "Understanding of random address selection"), (["error", "failure", "realistic", "scenario"], "Understanding of error simulation purpose"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 0.2 feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """The -r 20 flag causes 20% of reads to potentially target uninitialized addresses. This results in some reads failing with 'uninitialized read' errors, simulating realistic scenarios."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
