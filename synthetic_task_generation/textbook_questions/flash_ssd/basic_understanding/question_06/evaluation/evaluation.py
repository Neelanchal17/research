#!/usr/bin/env python3
"""
Evaluation script for: Garbage Collection Necessity
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth 0.2) key_concepts = [ (["full", "out of", "run out", "no free", "no space"], "Understanding that device becomes full"), (["fail", "failure", "cannot write", "write fail"], "Understanding that writes eventually fail"), (["dead", "stale", "invalid", "garbage", "reclaimable"], "Understanding of dead/stale pages"), (["block", "120", "12 block", "pages per block"], "Understanding of block structure"), (["garbage collection", "gc", "reclaim", "clean"], "Understanding why GC is needed"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 0.2 feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """Without garbage collection, the SSD will run out of free blocks and writes will fail. Even though there are dead pages that could be reclaimed, no cleaning happens so the device becomes full."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
