#!/usr/bin/env python3
"""
Evaluation script for: FSCK Understanding File System Structure
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding file system structure. Checks for key concepts about tracing file system hierarchy."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding of starting from root/inode 0
    if re.search(r"(root|inode\s*0|start.*root)", response_lower):
        score += 1.0  # Check for understanding of directory entries
    if re.search(r"(directory\s*entr|dir.*entr|\(name.*inode\)|tuple)", response_lower):
        score += 1.0  # Check for understanding of following inode references
    if re.search(r"(follow|trace|look.*up|recursive)", response_lower):
        score += 1.0  # Check for understanding of file vs directory type
    if re.search(r"(type.*[fd]|file.*director|[fd]\s*=)", response_lower):
        score += 1.0  # Check for mentioning specific paths or structure discovery
    if re.search(r"(/p|/m|path|hierarch|structure)", response_lower):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ Start at root inode 0, follow directory entries to find files and directories. Each entry is a (name, inode) tuple. Check inode type (f=file, d=directory). Recursively trace through directories to build the full path hierarchy. With seed 1: Files include /m, /p/w, /p/n/j, /p/n/l """
    result = evaluate(test_response)
    print(f"Test result: {result}")
