#!/usr/bin/env python3
"""
Evaluation script for: Effect of Rotation Rate on Disk Performance
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding rotation rate effects. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check understanding that rotation rate affects both rotation wait and transfer
    if re.search(r'(rotat|transfer).*(both|and)', response_lower) or \
        (re.search(r'rotat', response_lower) and re.search(r'transfer', response_lower)):
        score += 1.0 # Check understanding of inverse relationship or scaling
    if re.search(r'(inverse|scale|10.*slower|2.*slower|proportion)', response_lower):
        score += 1.0 # Check that seek time is independent of rotation rate
    if re.search(r'seek.*(independent|same|unchanged|unaffected)', response_lower):
        score += 1.0 # Check for specific values or understanding of the extreme cases
    if re.search(r'(1950|19500|390|750|3750)', response) or \
        re.search(r'(domin|extreme|slow.*rotation.*long)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ Slower rotation affects both rotation wait and transfer times. They scale inversely - -R 0.1 is 10x slower, making total time 1950 instead of 195. Seek time is independent of rotation rate. At extreme slow rates, rotation dominates total time. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
