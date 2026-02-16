#!/usr/bin/env python3
"""
Evaluation script for: XOR Checksum C Program
"""
import re

def evaluate(response: str) -> dict:
    """ Evaluate the C program for XOR checksum implementation. """
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for proper file handling (fopen, fclose)
    if re.search(r'fopen', response) and re.search(r'fclose', response):
        score += 1.0 # Check for binary mode reading
    if re.search(r'"rb"', response) or re.search(r'binary', response_lower):
        score += 1.0 # Check for unsigned char checksum
    if re.search(r'unsigned\s+char', response):
        score += 1.0 # Check for XOR operation
    if re.search(r'\^=|\^', response):
        score += 1.0 # Check for reading loop (fgetc, fread, or while loop)
    if re.search(r'(fgetc|fread|while.*EOF|while.*eof)', response):
        score += 1.0
    return {"score": score / max_score} 















if __name__ == "__main__": test_response = ''' #include <stdio.h> int main(int argc, char *argv[]) { FILE *fp = fopen(argv[1], "rb"); unsigned char checksum = 0; int byte; while ((byte = fgetc(fp)) != EOF) { checksum ^= byte; } fclose(fp); printf("%d\\n", checksum); return 0; } ''' result = evaluate(test_response)
    print(f"Test result: {result}")
