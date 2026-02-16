#!/usr/bin/env python3
"""
Evaluation script for: Effect of Seek Rate on Disk Performance
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for understanding seek rate effects. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check understanding that seek rate only affects seek time
    if re.search(r'(seek|only|affect|change)', response_lower) and \
        re.search(r'(rotat|transfer).*(same|unchanged|unaffected|no\s+effect)', response_lower):
        score += 1.0 # Check understanding of inverse relationship
    if re.search(r'(inverse|halv|double|proportion|faster.*less|slower.*more)', response_lower):
        score += 1.0 # Check that requests without seeks are unaffected
    if re.search(r'(-a\s*0|-a\s*6|no\s+seek|same\s+track).*(no\s+effect|unchanged|same)', response_lower):
        score += 1.0 # Check for specific values or general pattern recognition
    if re.search(r'(260|240|230|228|222|1020|800)', response) or \
        re.search(r'(random|scattered|multiple).*(benefit|faster)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ Seek rate only affects seek time, rotation and transfer remain unchanged. Higher seek rates mean faster seeking - seek time is inversely proportional. Requests like -a 0 and -a 6 that don't need seeks show no effect. For -a 30: -S 2 gives Total=260, -S 4 gives Total=240. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
