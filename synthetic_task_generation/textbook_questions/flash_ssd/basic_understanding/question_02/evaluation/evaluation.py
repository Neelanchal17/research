#!/usr/bin/env python3
"""
Evaluation script for: Flash State Tracking
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth 0.2) key_concepts = [ (["invalid", "erased", "valid", "state"], "Understanding of flash page states"), (["sequential", "sequentially", "page 0", "page 1", "fill"], "Understanding of sequential page allocation"), (["ftl", "mapping", "forward_map", "logical", "physical"], "Understanding of FTL mapping"), (["live", "stale", "dead", "overwrite", "rewrite"], "Understanding of page liveness"), (["-f", "show state", "intermediate"], "Understanding of using -F flag to show states"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 0.2 feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """Running the command shows flash states. Pages start as invalid, become erased when a block is cleaned, then valid when programmed. The FTL mapping tracks which pages are live. Using -F shows the intermediate states after each command."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
