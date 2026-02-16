#!/usr/bin/env python3
"""
Evaluation script for: Log-Structured SSD Operation Analysis
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth 0.2) key_concepts = [ (["log-structured", "log structured", "-t log"], "Understanding of log-structured SSD mode"), (["sequential", "sequentially", "next available", "append"], "Understanding of sequential write behavior"), (["ftl", "flash translation", "mapping", "forward_map"], "Understanding of FTL mapping"), (["write", "read", "trim"], "Identification of operation types"), (["seed", "-s", "random", "workload"], "Understanding of seed for reproducibility"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 0.2 feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """Running the simulator with -T log -s 1 -n 10 -C shows various write and read operations. The log-structured SSD writes data sequentially to physical pages while maintaining the FTL mapping table. Different seeds generate different random workloads."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
