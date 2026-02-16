#!/usr/bin/env python3
"""
Evaluation script for: SSD Performance Calculation
""" import re

def evaluate(response: str) -> dict:
    """Evaluate the student's answer."""
    response_lower = response.lower()
    score = 0.0 feedback = [] # Check for key concepts (each worth 0.2) key_concepts = [ (["erase", "1000", "microsecond", "us"], "Understanding of erase time"), (["program", "write", "40"], "Understanding of program/write time"), (["read", "10"], "Understanding of read time"), (["total", "sum", "calculate", "formula", "multiply"], "Understanding of total time calculation"), (["-s", "statistic", "count", "-e", "-w", "-r"], "Understanding of using -S flag or timing parameters"), ] for keywords, concept in key_concepts:
    if any(kw in response_lower for kw in keywords):
        score += 0.2 feedback.append(f"Correctly identified: {concept}") else: feedback.append(f"Missing: {concept}") return { "score": min(score, 1.0), "feedback": feedback } 















if __name__ == "__main__": test_response = """Total time is calculated by counting erases, programs and reads. With erase=1000us, program=40us, and read=10us, multiply each count by its time and sum them. Use -S to verify."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
