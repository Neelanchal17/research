#!/usr/bin/env python3
"""
Evaluation script for: FFS File Fragmentation Analysis
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate understanding of file fragmentation in FFS. Key concepts: 1. File /i fills the gaps left by deleted files 2. Blocks are interleaved/checkerboard pattern 3. This causes poor sequential read performance 4. Even within a group, fragmentation is problematic"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding that /i fills gaps/holes
    if any(
        term in response_lower for term in ["gap", "hole", "deleted", "empty", "freed"]
    ):
        score += 1.0  # Check for understanding of interleaved/checkerboard pattern
    if any(
        term in response_lower
        for term in [
            "interleave",
            "alternating",
            "checkerboard",
            "scatter",
            "non-contiguous",
            "fragment",
        ]
    ):
        score += 1.0  # Check for understanding of performance impact
    if any(
        term in response_lower
        for term in ["seek", "performance", "sequential", "latency", "slow"]
    ):
        score += 1.0  # Check for understanding the problem
    if any(
        term in response_lower
        for term in ["problematic", "problem", "issue", "bad", "degradation", "lost"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = """File /i fills the gaps left by deleted files, creating an interleaved pattern with remaining files. The blocks alternate in a checkerboard pattern. This is problematic because sequential reads now require seeking back and forth, degrading performance even though all blocks are in the same group."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
