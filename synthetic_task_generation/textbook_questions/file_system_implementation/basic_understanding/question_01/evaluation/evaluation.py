#!/usr/bin/env python3
"""
Evaluation script for: Tracing File System Operations
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for identifying file system operations from state changes. Checks for understanding of how each operation affects file system state."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # 5 key concepts # Check for understanding of creat() - allocates inode, no data block
    if re.search(r"creat", response_lower) and (
        re.search(r"inode.*alloc", response_lower)
        or re.search(r"no.*data.*block", response_lower)
        or re.search(r"address.*-1", response_lower)
    ):
        score += 1.0  # Check for understanding of mkdir() - allocates both inode and data block
    if re.search(r"mkdir", response_lower) and (
        re.search(r"(data.*block|both.*alloc)", response_lower)
        or re.search(r"(\..*\.\.|\.\s+and\s+\.\.)", response_lower)
    ):
        score += 1.0  # Check for understanding of write/append - allocates data block, updates address
    if re.search(r"(write|append)", response_lower) and (
        re.search(r"data.*block", response_lower)
        or re.search(r"address", response_lower)
    ):
        score += (
            1.0  # Check for understanding of link() - no new inode, refcnt increases
        )
    if re.search(r"link", response_lower) and (
        re.search(r"ref.*cnt|refcnt|reference.*count", response_lower)
        or re.search(r"no.*new.*inode", response_lower)
        or re.search(r"existing.*inode", response_lower)
    ):
        score += (
            1.0  # Check for understanding of unlink() - frees resources based on refcnt
        )
    if re.search(r"unlink", response_lower) and (
        re.search(r"(free|dealloc|remov)", response_lower)
        or re.search(r"ref.*cnt|refcnt", response_lower)
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """ creat() allocates an inode but no data block (address is -1). mkdir() allocates both an inode and a data block for . and .. entries. write/append allocates a data block and updates the inode's address field. link() creates a new directory entry pointing to an existing inode, incrementing refcnt. unlink() frees the inode and data block if refcnt becomes 0. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
