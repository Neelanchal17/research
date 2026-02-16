#!/usr/bin/env python3
"""
Evaluation script for: Greedy vs Optimal
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding greedy vs optimal scheduling. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for a concrete example
    if re.search(r'-a\s*\d+.*\d+.*\d+|block.*\d+.*\d+.*\d+', response_lower) or \
        re.search(r'(example|scenario|case|consider)', response_lower):
        score += 1.0 # Check for understanding of sequential/batching benefits
    if re.search(r'(sequential|adjacent|same.*track|batch)', response_lower):
        score += 1.0 # Check for understanding of local vs global optimization
    if re.search(r'(local|global|optimal)', response_lower) and \
        re.search(r'(not|sub|miss)', response_lower):
        score += 1.0 # Check for understanding why greedy is still used
    if re.search(r'(np.?hard|exponential|fast|practical|complex)', response_lower) or \
        re.search(r'(why|still|used|reason)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ Example: -a 7,15,8 where greedy might pick 7->15->8 but optimal is 7->8->15. Greedy misses sequential read opportunity on blocks 7,8 on same track. Local optimization doesn't guarantee global optimum. However, greedy is still used because finding optimal is NP-hard and greedy is fast and practical for dynamic workloads. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
