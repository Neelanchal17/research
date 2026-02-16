#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Inferring Commands and Block Liveness
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of LFS command inference and block liveness. Key concepts that should be mentioned: - How to identify different operations (create, write, delete, link) - How to determine block liveness (checkpoint -> imap -> inode -> data) - Complexity increases with more commands"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of operation identification operation_keywords = [ ("create" in response_lower or "creation" in response_lower), ("write" in response_lower), ("inode" in response_lower), ("directory" in response_lower or "dir" in response_lower), ] # Check for understanding of liveness determination liveness_keywords = [ ("live" in response_lower or "liveness" in response_lower), ("checkpoint" in response_lower or "imap" in response_lower), ("pointer" in response_lower or "point" in response_lower), ] # Check for understanding of complexity complexity_keywords = [ ("complex" in response_lower or "harder" in response_lower or "difficult" in response_lower), ("more" in response_lower and ("block" in response_lower or "command" in response_lower)), ] # Score based on coverage operation_score = sum(operation_keywords) / len(operation_keywords) liveness_score = sum(liveness_keywords) / len(liveness_keywords) complexity_score = sum(complexity_keywords) / len(complexity_keywords) score = (operation_score * 0.4 + liveness_score * 0.4 + complexity_score * 0.2) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ To determine the commands, look at the inodes and data blocks. File creations show new reg inodes, directory creations show new dir inodes. Block liveness is determined by following pointers from the checkpoint region through the imap to inodes to data blocks. With more commands, it becomes harder to track all the blocks and their relationships. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
