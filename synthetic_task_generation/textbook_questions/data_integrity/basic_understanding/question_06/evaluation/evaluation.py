#!/usr/bin/env python3
"""
Evaluation script for: Same XOR Checksum, Different Data
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the response for finding different data with same XOR checksum. """
    response_lower = response.lower()
    score = 0.0
    max_score = 3.0
    # Check for two different data examples data_patterns = re.findall(r'-D\s*[\d,]+', response, re.IGNORECASE)
    if len(data_patterns) >= 2:
        score += 1.0 # Check for explanation about commutativity or x^x=0
    if re.search(r'(commutativ|reorder|x\s*\^\s*x|identical.*pair|same.*byte)', response_lower):
        score += 1.0 # Check for understanding the XOR property or weakness
    if re.search(r'(weakness|cannot.*detect|xor.*0|cancel)', response_lower):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = """ -D 1,2,3,4 and -D 4,3,2,1 both give XOR=4. XOR is commutative and x^x=0. Weakness: cannot detect reordering or identical pair insertions. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
