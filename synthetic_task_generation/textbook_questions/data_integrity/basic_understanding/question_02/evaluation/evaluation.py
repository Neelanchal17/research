#!/usr/bin/env python3
"""
Evaluation script for: Varying Seed for Checksums
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for checksum calculations with varying seeds. Checks for evidence of computing checksums with different seeds. """
    response_lower = response.lower()
    score = 0.0
    max_score = 3.0
    # Check for mention of using different seeds
    if re.search(r'(-s\s*\d|seed\s*[=:]\s*\d|seed\s+\d)', response_lower):
        score += 1.0 # Check for computing multiple checksum types checksum_types = 0
    if re.search(r'additive', response_lower): checksum_types += 1 if re.search(r'xor', response_lower): checksum_types += 1 if re.search(r'fletcher', response_lower): checksum_types += 1 if checksum_types >= 2:
        score += 1.0 # Check for multiple data sets or numerical results numbers = re.findall(r'\b\d+\b', response)
    if len(numbers) >= 6: # At least a few data values and checksums score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": # Test with expected answer
    test_response = """ With -s 1: Data 98, 7, 207, 102 Additive: 158, XOR: 16, Fletcher: (159, 189) """
    result = evaluate(test_response)
    print(f"Test result: {result}")
