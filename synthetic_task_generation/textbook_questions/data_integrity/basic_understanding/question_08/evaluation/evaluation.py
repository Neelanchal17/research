#!/usr/bin/env python3
"""
Evaluation script for: Fletcher Checksum Collision
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for finding Fletcher checksum collisions. """
    response_lower = response.lower()
    score = 0.0
    max_score = 3.0
    # Check for providing collision examples (two different data sets) data_patterns = re.findall(r'-D\s*[\d,]+', response, re.IGNORECASE)
    if len(data_patterns) >= 2:
        score += 1.0 # Check for understanding mod 255 arithmetic
    if re.search(r'(mod\s*255|255\s*mod|modulo|modular)', response_lower):
        score += 1.0 # Check for explanation of when/why collisions occur
    if re.search(r'(collision|same.*fletcher|fletcher.*same|65025|255\s*\*\s*255)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ -D 0,1,2,3 and -D 255,1,2,3 both give Fletcher=(6,10) This collision occurs because 255 mod 255 = 0. With only 65025 possible values, collisions are inevitable. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
