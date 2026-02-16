#!/usr/bin/env python3
"""
Evaluation script for: Workload Skew Effects on SSD
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth ~0.167) key_concepts = [ (["-k", "80/20", "skew", "80%", "20%"], "Understanding of skew parameter"), (["hot", "cold", "frequent", "concentrated"], "Understanding of hot/cold data concept"), (["dead page", "dead", "garbage", "gc"], "Understanding of dead page accumulation"), (["wear", "erase count", "lifespan", "leveling"], "Understanding of wear implications"), (["-k 100", "first 100", "uniform", "initial"], "Understanding of -k delayed skew"), (["mixed", "worst case", "copy", "relocate", "amplification"], "Understanding of mixed hot/cold impact on GC"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 1.0 / len(key_concepts) feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """With -K 80/20, 80% of writes go to 20% of addresses creating hot data. This concentrates wear on certain blocks. The -k 100 flag creates uniform data first, then applies skew, mixing hot and cold data which is worst case for GC."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
