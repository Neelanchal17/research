#!/usr/bin/env python3
"""
Evaluation script for: FIFO vs SSTF Scheduling
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding FIFO vs SSTF scheduling. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for correct optimal order (7, 8, 30)
    if re.search(r'7.*8.*30|order.*7.*8.*30', response_lower) or \
        re.search(r'(nearby|same\s+track|adjacent).*first', response_lower):
        score += 1.0 # Check for FIFO total time around 795
    if re.search(r'fifo.*(795|79[0-9])|795.*fifo', response_lower) or \
        re.search(r'795', response):
        score += 1.0 # Check for SSTF total time around 375
    if re.search(r'sstf.*(375|37[0-9])|375.*sstf', response_lower) or \
        re.search(r'375', response):
        score += 1.0 # Check for understanding of why SSTF is better (avoiding back-and-forth)
    if re.search(r'(back.*forth|avoid|reduc|improv|better|efficient)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ Optimal order is 7, 8, 30 to service nearby blocks first. FIFO gives total time 795 with back-and-forth seeking. SSTF gives total time 375, a significant improvement. SSTF avoids unnecessary seeks by choosing the closest block. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
