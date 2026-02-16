#!/usr/bin/env python3
"""
Evaluation script for: Effect of Chunk Size on RAID Mappings
"""


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of chunk size effects on RAID mappings."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding that chunk size affects how many blocks go to same disk
    if any(
        term in response_lower
        for term in ["consecutive", "contiguous", "same disk", "multiple blocks"]
    ):
        score += 1.0  # Check for understanding of parallelism tradeoff
    if "parallel" in response_lower:
        score += 1.0  # Check for understanding that larger chunks reduce parallelism
    if any(
        term in response_lower
        for term in ["larger chunk", "big chunk", "increase chunk"]
    ):
        if any(
            term in response_lower
            for term in ["less parallel", "reduce parallel", "fewer disk"]
        ):
            score += 1.0
        elif any(
            term in response_lower for term in ["positioning", "seek", "overhead"]
        ):
            score += 1.0  # Check for specific mapping formula or example
    if any(
        term in response_lower
        for term in ["chunk number", "modulo", "mod", "%", "divide"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """Larger chunk sizes mean more consecutive blocks go to the same disk. This reduces parallelism but also reduces positioning overhead. The mapping uses chunk_number = block / chunk_size, then disk = chunk_number % num_disks."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
