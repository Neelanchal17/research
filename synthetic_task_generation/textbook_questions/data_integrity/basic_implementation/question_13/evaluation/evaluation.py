#!/usr/bin/env python3
"""
Evaluation script for: Block Checksum Tools
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the block checksum tools implementation. """
    response_lower = response.lower()
    score = 0.0
    max_score = 6.0
    # Check for 4KB block size definition
    if re.search(r'(4096|4kb|4\s*kb|block_size)', response_lower):
        score += 1.0 # Check for create-csum program
    if re.search(r'create.?csum', response_lower):
        score += 1.0 # Check for check-csum program
    if re.search(r'check.?csum', response_lower):
        score += 1.0 # Check for fread/fwrite block operations
    if re.search(r'fread|fwrite', response):
        score += 1.0 # Check for comparison logic
    if re.search(r'(compare|!=|stored|computed)', response_lower):
        score += 1.0 # Check for corruption detection/reporting
    if re.search(r'(corrupt|error|problem|mismatch)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ create-csum.c reads 4096-byte blocks with fread, computes checksum, writes with fwrite. check-csum.c compares computed vs stored checksums. Reports corruption if they don't match. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
