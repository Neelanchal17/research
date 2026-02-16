#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: File Size and Sparse Files
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of file size and sparse files. Key concepts: - Size field reflects logical file size - Sparse files have holes - Offset affects file size even with same data amount"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of the two commands command_keywords = [ ("offset" in response_lower), ("size" in response_lower), ("block" in response_lower), ] # Check for understanding of sparse files sparse_keywords = [ ("sparse" in response_lower or "hole" in response_lower), ("logical" in response_lower or "physical" in response_lower), ("-1" in response_lower or "empty" in response_lower or "null" in response_lower), ] # Check for understanding of size field size_keywords = [ ("inode" in response_lower), ("size" in response_lower and ("1" in response_lower or "8" in response_lower)), ("pointer" in response_lower), ] # Score based on coverage command_score = sum(command_keywords) / len(command_keywords) sparse_score = sum(sparse_keywords) / len(sparse_keywords) size_score = sum(size_keywords) / len(size_keywords) score = (command_score * 0.3 + sparse_score * 0.35 + size_score * 0.35) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Writing at offset 0 gives size 1, writing at offset 7 gives size 8. The second creates a sparse file with holes (empty pointers -1) in the inode. The size field is logical, reflecting the highest offset written to. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
