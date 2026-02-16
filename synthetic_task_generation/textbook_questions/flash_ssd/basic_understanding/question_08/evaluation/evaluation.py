#!/usr/bin/env python3
"""
Evaluation script for: Garbage Collection Overhead Analysis
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth ~0.167) key_concepts = [ (["-j", "gc", "garbage collector", "collector"], "Understanding of -J flag / GC tracing"), (["read", "live page", "copy"], "Understanding GC reads live pages"), (["write amplification", "extra write", "more write"], "Understanding of write amplification"), (["ideal", "-t ideal", "no erase", "baseline"], "Comparison with ideal SSD"), (["direct", "worse", "many more", "every write"], "Comparison with direct approach"), (["superior", "better", "fewer", "less"], "Understanding log-structured is better than direct"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 1.0 / len(key_concepts) feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """The -J flag shows GC reading live pages and writing them to new locations. GC causes write amplification. Compared to ideal (no erases), log-structured has overhead. But direct is much worse with erases on every write. Log-structured is superior overall."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
