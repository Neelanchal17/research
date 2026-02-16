#!/usr/bin/env python3
"""
Evaluation script for: RAID Performance Estimation for Random Reads
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of RAID random read performance."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding that all disks service reads in RAID-0
    if "raid-0" in response_lower or "raid 0" in response_lower:
        if any(term in response_lower for term in ["all disk", "4 disk", "all 4"]):
        score += 1.0 # Check for understanding RAID-1 read behavior
    if "raid-1" in response_lower or "raid 1" in response_lower:
        if any(term in response_lower for term in ["either", "mirror", "both"]):
        score += 1.0 # Check for understanding RAID-4 parity disk limitation
    if "raid-4" in response_lower or "raid 4" in response_lower:
        if any(term in response_lower for term in ["3 disk", "three disk", "parity", "data disk"]):
        score += 1.0 # Check for understanding RAID-5 distributed reads
    if "raid-5" in response_lower or "raid 5" in response_lower:
        if any(term in response_lower for term in ["distribut", "all disk", "4 disk"]):
        score += 1.0 # Check for quantitative understanding (seek time, load distribution)
    if any(term in response_lower for term in ["25 read", "33 read", "seek", "10ms", "250", "330"]):
        score += 1.0
    return {"score": score / max_score}












if __name__ == "__main__":  # Test with expected answer
    test_response = """RAID-0 uses all 4 disks for reads, about 25 reads each. RAID-1 can use either mirror copy. RAID-4 only uses 3 data disks, parity disk not used for reads, 33 reads each. RAID-5 distributes across all 4 disks. With 10ms seek time, RAID-0/1/5 take about 250ms, RAID-4 about 330ms."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
