#!/usr/bin/env python3
"""
Evaluation script for: Different Additive and XOR Checksum
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for finding data with different additive and XOR checksums. """
    response_lower = response.lower()
    score = 0.0
    max_score = 3.0
    # Check for a valid example with multiple non-zero bytes
    if re.search(r'-D\s*\d+,\s*\d+,\s*\d+,\s*\d+', response, re.IGNORECASE):
        score += 1.0 # Check for explanation involving multiple bytes or carry/bitwise difference
    if re.search(r'(multiple.*byte|carry|bitwise|most.*data|non.?zero)', response_lower):
        score += 1.0 # Check for computed different checksum values
    if re.search(r'additive', response_lower) and re.search(r'xor', response_lower) and \
        re.search(r'different|not.*equal|!=', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ Example: -D 1,2,3,4 Additive = 10, XOR = 4, they are different. This occurs with multiple non-zero bytes because XOR is bitwise. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
