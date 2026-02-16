#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Multiple Writes and Block Liveness
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of block liveness after multiple writes. Key concepts: - Each write creates new inode version - Data blocks remain live - Intermediate inodes/imaps become dead - Demonstrates need for garbage collection"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of write behavior write_keywords = [ ("write" in response_lower), ("data block" in response_lower or "data" in response_lower), ("inode" in response_lower), ] # Check for understanding of liveness liveness_keywords = [ ("live" in response_lower), ("dead" in response_lower or "supersede" in response_lower or "garbage" in response_lower), ("version" in response_lower or "new" in response_lower), ] # Check for understanding of implications implication_keywords = [ ("garbage" in response_lower or "gc" in response_lower or "collection" in response_lower), ("intermediate" in response_lower or "multiple" in response_lower), ] # Score based on coverage write_score = sum(write_keywords) / len(write_keywords) liveness_score = sum(liveness_keywords) / len(liveness_keywords) implication_score = sum(implication_keywords) / len(implication_keywords) score = (write_score * 0.35 + liveness_score * 0.45 + implication_score * 0.2) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Each write creates a new data block, new inode version, and new imap. The data blocks are all live since they hold file content. The intermediate inode versions become dead, only the final inode is live. This creates garbage that needs collection. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
