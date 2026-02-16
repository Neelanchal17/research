#!/usr/bin/env python3
"""
Evaluation script for: Scheduling Window Size
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding scheduling window effects. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check understanding that window=1 makes all policies equivalent
    if re.search(r'window.*1.*(same|equivalent|identical|fifo)', response_lower) or \
        re.search(r'(same|equivalent|identical).*window.*1', response_lower):
        score += 1.0 # Check for diminishing returns understanding
    if re.search(r'(diminish|taper|marginal|small.*additional)', response_lower):
        score += 1.0 # Check for reasonable window size recommendations
    if re.search(r'(8|16|32).*(window|request)', response_lower) or \
        re.search(r'(moderate|reasonable).*window', response_lower):
        score += 1.0 # Check for practical implications (NCQ or real disk behavior)
    if re.search(r'(ncq|native\s+command|sata|practical|real)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ With window=1, all policies are equivalent since only one request is visible. Performance improves with larger windows but shows diminishing returns. A window of 8-16 captures most benefit. Real disks and NCQ typically use window of 32. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
