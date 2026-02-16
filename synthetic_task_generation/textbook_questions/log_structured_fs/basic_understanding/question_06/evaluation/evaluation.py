#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Single Write vs Multiple Writes and Buffering
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of buffering importance in LFS. Key concepts: - Single write creates fewer inode/imap versions - Multiple writes create garbage - Buffering reduces overhead and garbage"""
    response_lower = response.lower()
    score = 0.0  # Check for comparison understanding comparison_keywords = [ ("single" in response_lower or "one" in response_lower or "batch" in response_lower), ("multiple" in response_lower or "separate" in response_lower or "individual" in response_lower), ("inode" in response_lower), ] # Check for liveness/garbage understanding liveness_keywords = [ ("dead" in response_lower or "garbage" in response_lower), ("live" in response_lower or "fewer" in response_lower), ("version" in response_lower or "update" in response_lower), ] # Check for buffering understanding buffering_keywords = [ ("buffer" in response_lower or "memory" in response_lower), ("overhead" in response_lower or "efficien" in response_lower or "performance" in response_lower), ("segment" in response_lower or "batch" in response_lower), ] # Score based on coverage comparison_score = sum(comparison_keywords) / len(comparison_keywords) liveness_score = sum(liveness_keywords) / len(liveness_keywords) buffering_score = sum(buffering_keywords) / len(buffering_keywords) score = (comparison_score * 0.3 + liveness_score * 0.3 + buffering_score * 0.4) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ A single write of 4 blocks creates only one inode version compared to 4 versions with separate writes. This means less garbage and fewer dead blocks. Buffering in memory allows batching writes together, reducing metadata overhead and improving performance. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
