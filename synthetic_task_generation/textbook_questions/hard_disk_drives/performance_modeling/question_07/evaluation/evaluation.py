#!/usr/bin/env python3
"""
Evaluation script for: Zone Bit Recording
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding zone bit recording. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for correct block counts per track
    if re.search(r'36.*block|outer.*36', response_lower) or \
        re.search(r'18.*block|middle.*18', response_lower):
        score += 1.0 # Check for bandwidth calculation or transfer time understanding
    if re.search(r'(bandwidth|transfer).*(10|20|30)', response_lower) or \
        re.search(r'0\.[01].*sector|sector.*0\.[01]', response_lower):
        score += 1.0 # Check understanding that outer is faster
    if re.search(r'outer.*(faster|higher|more|3x|triple)', response_lower) or \
        re.search(r'(faster|higher|more).*outer', response_lower):
        score += 1.0 # Check for practical implications
    if re.search(r'(frequent|hot|important).*data.*(outer|faster)', response_lower) or \
        re.search(r'(capacity|zone|zbr)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ With -z 10,20,30, outer track has 36 blocks, middle 18, inner 12. Transfer time is 10, 20, 30 time units respectively. Bandwidth: outer 0.1, middle 0.05, inner 0.033 sectors/time. Outer track is 3x faster, so frequently accessed data should go there. ZBR increases total disk capacity. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
