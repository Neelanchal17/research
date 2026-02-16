#!/usr/bin/env python3
"""
Evaluation script for: 16-bit CRC Implementation
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the CRC-16 implementation response. """
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for polynomial definition
    if re.search(r'(polynomial|poly|0x1021|crc.?16)', response_lower):
        score += 1.0 # Check for bit shifting operations (core of CRC)
    if re.search(r'(<<|>>|shift)', response):
        score += 1.0 # Check for XOR in the algorithm
    if re.search(r'\^|xor', response_lower):
        score += 1.0 # Check for performance discussion
    if re.search(r'(performance|speed|slower|faster|table)', response_lower):
        score += 1.0 # Check for error detection discussion
    if re.search(r'(error.*detect|single.*bit|double.*bit|burst)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ CRC-16 uses polynomial 0x1021. Implementation uses bit shifting and XOR. Table lookup improves performance. Detects all single-bit and double-bit errors, plus burst errors. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
