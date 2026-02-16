#!/usr/bin/env python3
"""
Evaluation script for: Comparing Checksums for Reordered Data
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for comparing checksums on reordered data. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for correct additive checksum (10 for both)
    if re.search(r'additive.*10|10.*additive', response_lower) or \
        re.search(r'additive.*(same|identical)', response_lower):
        score += 1.0 # Check for correct XOR checksum (4 for both)
    if re.search(r'xor.*4\b|4.*xor', response_lower) or \
        re.search(r'xor.*(same|identical)', response_lower):
        score += 1.0 # Check for Fletcher being different (20 vs 30, or noting difference)
    if re.search(r'fletcher.*(different|change|20.*30|30.*20)', response_lower) or \
        (re.search(r'\b20\b', response) and re.search(r'\b30\b', response)):
        score += 1.0 # Check for explanation of why Fletcher is better (order/position sensitive)
    if re.search(r'(order|position|reorder|transpos|detect)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ -D 1,2,3,4: Additive=10, XOR=4, Fletcher=(10,20) -D 4,3,2,1: Additive=10 (same), XOR=4 (same), Fletcher=(10,30) (different) Fletcher detects reordering because it is position-sensitive. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
