#!/usr/bin/env python3
"""
Evaluation script for: RAID Mapping Tests with Different RAID Levels
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of RAID mappings. Checks for key concepts in RAID-0, RAID-1, RAID-4, and RAID-5."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for RAID-0 striping concept
    if any(term in response_lower for term in ["raid-0", "raid 0", "striping"]):
        if any(
            term in response_lower
            for term in ["modulo", "mod", "%", "round-robin", "round robin"]
        ):
            score += 1.0  # Check for RAID-1 mirroring concept
    if any(term in response_lower for term in ["raid-1", "raid 1", "mirror"]):
        if any(
            term in response_lower for term in ["two", "2", "copy", "copies", "pair"]
        ):
            score += 1.0  # Check for RAID-4 parity concept
    if any(term in response_lower for term in ["raid-4", "raid 4"]):
        if any(term in response_lower for term in ["parity", "last disk", "dedicated"]):
            score += 1.0  # Check for RAID-5 rotating parity concept
    if any(term in response_lower for term in ["raid-5", "raid 5"]):
        if any(term in response_lower for term in ["rotat", "distribut", "spread"]):
            score += 1.0  # Check for LA vs LS distinction
    if any(
        term in response_lower for term in ["left-symmetric", "left symmetric", "ls"]
    ) or any(
        term in response_lower for term in ["left-asymmetric", "left asymmetric", "la"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """For RAID-0 striping, Disk = A % N using round-robin. RAID-1 mirrors each block to two disks. RAID-4 has parity on the last disk. RAID-5 rotates parity across disks. Left-symmetric and left-asymmetric differ in data distribution."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
