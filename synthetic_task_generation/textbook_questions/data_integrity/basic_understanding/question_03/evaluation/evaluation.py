#!/usr/bin/env python3
"""
Evaluation script for: Same Additive and XOR Checksum
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for finding data with equal additive and XOR checksums. """
    response_lower = response.lower()
    score = 0.0
    max_score = 3.0
    # Check for a valid example (single non-zero byte is the easiest)
    if re.search(r'-D\s*\d+,\s*0,\s*0,\s*0|-D\s*0,\s*\d+,\s*0,\s*0|-D\s*0,\s*0,\s*\d+,\s*0|-D\s*0,\s*0,\s*0,\s*\d+', response, re.IGNORECASE):
        score += 1.0
        elif re.search(r'single.*non.?zero|one.*non.?zero|only.*one.*byte', response_lower):
        score += 1.0 # Check for explanation of when this occurs
    if re.search(r'(sum.*equal.*xor|xor.*equal.*sum|single.*byte|one.*non.?zero)', response_lower):
        score += 1.0 # Check for understanding of the general principle
    if re.search(r'(when|general|occur|condition|case)', response_lower) and \
        (re.search(r'additive', response_lower) and re.search(r'xor', response_lower)):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ Example: -D 4,0,0,0 This occurs when there is only one non-zero byte. The additive and XOR checksums are equal when sum equals XOR. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
