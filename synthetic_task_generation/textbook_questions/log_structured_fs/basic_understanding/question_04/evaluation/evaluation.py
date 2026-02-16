#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Determining Valid Pathnames
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of determining valid pathnames. Key concepts: - Tracking creates and deletes - Understanding hard links - Reading directory structure from disk state"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of operations affecting validity operation_keywords = [ ("create" in response_lower), ("delete" in response_lower or "remove" in response_lower), ("link" in response_lower), ("directory" in response_lower or "file" in response_lower), ] # Check for understanding of tracking method tracking_keywords = [ ("path" in response_lower), ("valid" in response_lower or "live" in response_lower), ("root" in response_lower), ("entr" in response_lower or "track" in response_lower), ] # Score based on coverage operation_score = sum(operation_keywords) / len(operation_keywords) tracking_score = sum(tracking_keywords) / len(tracking_keywords) score = (operation_score * 0.5 + tracking_score * 0.5) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Track valid pathnames by starting with root and applying each operation. Creates add new files/directories, deletes remove entries. Links add additional paths to existing inodes. Read directory entries to find valid names. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
