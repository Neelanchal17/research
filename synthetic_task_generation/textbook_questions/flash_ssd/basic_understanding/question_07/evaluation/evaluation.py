#!/usr/bin/env python3
"""
Evaluation script for: Garbage Collection Watermarks
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth 0.2) key_concepts = [ (["high watermark", "-g", "trigger", "start"], "Understanding of high watermark"), (["low watermark", "-g", "stop", "target"], "Understanding of low watermark"), (["less than", "lower", "<", "before"], "Understanding of watermark relationship"), (["8", "6", "4", "reasonable", "working"], "Suggesting reasonable watermark values"), (["gc", "garbage collect", "clean", "reclaim", "erase"], "Understanding of GC process"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 0.2 feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """Reasonable watermarks would be -G 8 -g 6. The high watermark triggers GC when 8 blocks are in use, and GC stops when blocks in use drops to 6. The low must be less than high."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
