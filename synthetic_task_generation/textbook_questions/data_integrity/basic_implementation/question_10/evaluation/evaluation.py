#!/usr/bin/env python3
"""
Evaluation script for: Fletcher Checksum C Program
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the C program for Fletcher checksum implementation. """
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for proper file handling (fopen, fclose)
    if re.search(r'fopen', response) and re.search(r'fclose', response):
        score += 1.0 # Check for mod 255 (crucial for Fletcher)
    if re.search(r'%\s*255', response):
        score += 1.0 # Check for two variables (a and b, or sum1 and sum2)
    if re.search(r'(unsigned.*a.*b|sum1.*sum2|\ba\b.*\bb\b)', response_lower):
        score += 1.0 # Check for addition operation on both sums
    if re.search(r'\+.*byte|\+=', response_lower):
        score += 1.0 # Check for reading loop
    if re.search(r'(fgetc|fread|while.*EOF)', response):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = ''' #include <stdio.h> int main(int argc, char *argv[]) { FILE *fp = fopen(argv[1], "rb"); unsigned int a = 0, b = 0; int byte; while ((byte = fgetc(fp)) != EOF) { a = (a + byte) % 255; b = (b + a) % 255; } fclose(fp); printf("(%d, %d)\\n", a, b); return 0; } ''' result = evaluate(test_response)
    print(f"Test result: {result}")
