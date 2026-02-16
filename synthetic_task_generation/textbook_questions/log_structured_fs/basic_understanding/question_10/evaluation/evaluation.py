#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Inode Allocation Policies
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of inode allocation policies. Key concepts: - Sequential clusters inodes, random spreads them - Affects imap chunk usage - Implications for performance and locality"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of sequential behavior sequential_keywords = [ ("sequential" in response_lower), ("cluster" in response_lower or "together" in response_lower or "one" in response_lower), ("1" in response_lower or "2" in response_lower or "first" in response_lower), ] # Check for understanding of random behavior random_keywords = [ ("random" in response_lower), ("scatter" in response_lower or "spread" in response_lower or "multiple" in response_lower), ] # Check for understanding of implications implication_keywords = [ ("imap" in response_lower or "chunk" in response_lower), ("checkpoint" in response_lower or "performance" in response_lower), ("local" in response_lower or "cache" in response_lower or "efficien" in response_lower), ] # Score based on coverage sequential_score = sum(sequential_keywords) / len(sequential_keywords) random_score = sum(random_keywords) / len(random_keywords) implication_score = sum(implication_keywords) / len(implication_keywords) score = (sequential_score * 0.3 + random_score * 0.3 + implication_score * 0.4) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Sequential allocation assigns inodes 1, 2, 3... keeping them clustered in one imap chunk. Random scatters inodes across multiple chunks. This affects imap usage, checkpoint region, and performance through cache locality effects. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
