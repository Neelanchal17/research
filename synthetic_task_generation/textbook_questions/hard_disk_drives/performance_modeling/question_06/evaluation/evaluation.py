#!/usr/bin/env python3
"""
Evaluation script for: Track Skew
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding track skew. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check understanding of the problem (rotation during seek)
    if re.search(r'(rotat|spin).*(seek|during|while)', response_lower) or \
        re.search(r'(miss|pass|past).*(block|sector)', response_lower):
        score += 1.0 # Check for correct skew values
    if re.search(r'(-o\s*2|skew.*2|2.*block)', response_lower) and \
        re.search(r'(-s\s*1|seek.*1|default)', response_lower):
        score += 1.0 # Check for formula or relationship
    if re.search(r'(formula|ceil|track.*width|40.*30)', response_lower) or \
        re.search(r'skew.*=.*seek|seek.*\/.*block', response_lower):
        score += 1.0 # Check understanding that faster seeks need less skew
    if re.search(r'(faster|fast|high).*seek.*(less|smaller|lower).*skew', response_lower) or \
        re.search(r'skew.*decreas|less.*rotat', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ The problem is the disk rotates during the seek, causing block 12 to pass by. With -S 1, skew of 2 (-o 2) is needed. Formula: skew = ceil((track_width / seek_speed) / block_size) = ceil(40/30) = 2 Faster seeks need less skew since the disk rotates less during seek. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
