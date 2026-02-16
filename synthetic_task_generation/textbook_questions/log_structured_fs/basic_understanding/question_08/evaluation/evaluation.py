#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: File Creation vs Directory Creation
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of file vs directory creation. Key concepts: - Different inode types (reg vs dir) - Different initial size and refs - Directory has . and .. entries"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of similarities similarity_keywords = [ ("parent" in response_lower or "root" in response_lower), ("inode" in response_lower), ("imap" in response_lower), ] # Check for understanding of differences difference_keywords = [ ("type" in response_lower and ("reg" in response_lower or "dir" in response_lower)), ("size" in response_lower), ("ref" in response_lower), ("." in response_lower or "dot" in response_lower), ] # Check for structural understanding structure_keywords = [ ("file" in response_lower and "directory" in response_lower), ("data block" in response_lower or "data" in response_lower), ("entry" in response_lower or "entries" in response_lower), ] # Score based on coverage similarity_score = sum(similarity_keywords) / len(similarity_keywords) difference_score = sum(difference_keywords) / len(difference_keywords) structure_score = sum(structure_keywords) / len(structure_keywords) score = (similarity_score * 0.3 + difference_score * 0.4 + structure_score * 0.3) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Both create a new inode and update the parent directory and imap. Files have type reg with size 0 and refs 1. Directories have type dir with size 1, refs 2, and include . and .. entries in their data block. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
