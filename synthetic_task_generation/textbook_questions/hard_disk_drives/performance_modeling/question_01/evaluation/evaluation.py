#!/usr/bin/env python3
"""
Evaluation script for: Computing Disk Access Times
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for disk access time calculations. Checks for key values that should appear in a correct answer."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # 5 test cases # Check for -a 0 answer (seek=0, rotate~165, total~195)
    if re.search(r"(seek\s*[=:]\s*0|no\s+seek)", response_lower) and re.search(
        r"(165|195|rotat.*16[0-9])", response_lower
    ):
        score += 1.0  # Check for -a 6 answer (rotate~345, total~375)
    if re.search(r"(345|375|34[0-9])", response):
        score += 1.0  # Check for -a 30 answer (seek~80, total~300)
    if re.search(r"(seek.*80|80.*seek)", response_lower) or re.search(
        r"(300|two\s+track|2\s+track)", response_lower
    ):
        score += 1.0  # Check for -a 7,30,8 answer (total~795)
    if re.search(r"(795|79[0-9])", response):
        score += 1.0  # Check for -a 10,11,12,13 answer (mentions sequential access or track change)
    if re.search(r"(585|58[0-9]|sequential|track\s+change)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ For -a 0: Seek=0, Rotate=165, Transfer=30, Total=195 For -a 6: Seek=0, Rotate=345, Transfer=30, Total=375 For -a 30: Seek=80, Rotate=190, Transfer=30, Total=300 For -a 7,30,8: Total=795 For -a 10,11,12,13: Total=585 with sequential access and track change """
    result = evaluate(test_response)
    print(f"Test result: {result}")
