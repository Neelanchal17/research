#!/usr/bin/env python3
"""
Evaluation script for: Same Additive Checksum, Different Data
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for finding different data with same additive checksum. """
    response_lower = response.lower()
    score = 0.0
    max_score = 3.0
    # Check for two different data examples data_patterns = re.findall(r'-D\s*[\d,]+', response, re.IGNORECASE)
    if len(data_patterns) >= 2:
        score += 1.0 # Check for explanation about commutativity or reordering
    if re.search(r'(commutativ|reorder|rearrang|order.*matter|swap|same.*sum)', response_lower):
        score += 1.0 # Check for understanding this is a weakness
    if re.search(r'(weakness|cannot.*detect|limitation|problem)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ -D 1,2,3,4 and -D 4,3,2,1 both give additive=10. Additive checksum is commutative, so reordering gives same result. This is a weakness - cannot detect byte swapping. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
