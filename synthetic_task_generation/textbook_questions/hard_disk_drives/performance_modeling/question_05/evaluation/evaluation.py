#!/usr/bin/env python3
"""
Evaluation script for: SATF vs SSTF Scheduling
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding SATF vs SSTF. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check understanding that SATF considers both seek and rotation
    if re.search(r'(satf|shortest\s+access).*(rotat|both|total|access)', response_lower) or \
        re.search(r'(seek.*rotat|rotat.*seek)', response_lower):
        score += 1.0 # Check that for -a 7,30,8 there's no difference
    if re.search(r'(no\s+differ|same|7.*30.*8.*same)', response_lower):
        score += 1.0 # Check understanding of when SATF outperforms SSTF
    if re.search(r'(nearby|adjacent|close).*(track)', response_lower) or \
        re.search(r'(rotat|position).*differ', response_lower):
        score += 1.0 # Check for understanding of trade-off or providing an example
    if re.search(r'(trade.?off|example|faster\s+seek|fast.*seek)', response_lower) or \
        re.search(r'(saved|gain).*rotat.*(exceed|greater|more)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ SATF considers both seek and rotation time, not just seek like SSTF. For -a 7,30,8 there's no difference since blocks are on same/different tracks. SATF outperforms SSTF when requests are on nearby tracks with different rotational positions. When time saved on rotation exceeds extra seek time, SATF wins. Example: adjacent tracks with good rotational positioning. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
