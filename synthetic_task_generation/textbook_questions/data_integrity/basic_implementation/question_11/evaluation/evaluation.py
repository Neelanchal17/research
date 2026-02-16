#!/usr/bin/env python3
"""
Evaluation script for: Checksum Performance Comparison
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the performance comparison response. """
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for timing code (gettimeofday or similar)
    if re.search(r'(gettimeofday|clock_gettime|time\.h|sys/time)', response_lower):
        score += 1.0 # Check for comparison conclusion (XOR faster)
    if re.search(r'(xor.*faster|faster.*xor|xor.*quick)', response_lower):
        score += 1.0 # Check for discussion of error detection quality
    if re.search(r'(error.*detect|detect.*error|fletcher.*better|checking.*ability)', response_lower):
        score += 1.0 # Check for scaling analysis or file size discussion
    if re.search(r'(linear|scale|file.*size|size.*change)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ Use gettimeofday from sys/time.h to measure performance. XOR is faster because it has fewer operations per byte. Fletcher has better error detection capability. Both scale linearly with file size. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
