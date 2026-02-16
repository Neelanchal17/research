#!/usr/bin/env python3
"""
Evaluation script for: RAID Random Write Performance Scaling
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of RAID random write performance."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding of RAID-1 write overhead (2x)
    if "raid-1" in response_lower or "raid 1" in response_lower:
        if any(term in response_lower for term in ["two", "2", "double", "both disk", "mirror"]):
        score += 1.0 # Check for understanding of RAID-4 parity bottleneck
    if "raid-4" in response_lower or "raid 4" in response_lower:
        if any(term in response_lower for term in ["bottleneck", "small write", "parity disk", "doesn't scale", "does not scale"]):
        score += 1.0 # Check for understanding of read-modify-write / 4 I/Os per write
    if any(term in response_lower for term in ["read-modify-write", "4 i/o", "four i/o", "2 read", "two read"]):
        score += 1.0 # Check for understanding of RAID-5 advantage (distributed parity)
    if "raid-5" in response_lower or "raid 5" in response_lower:
        if any(term in response_lower for term in ["distribut", "rotat", "parallel", "scale"]):
        score += 1.0 # Check for time estimates
    if any(term in response_lower for term in ["250ms", "500ms", "1000ms", "2000ms", "time estimate"]):
        score += 1.0
    return {"score": score / max_score}












if __name__ == "__main__":  # Test with expected answer
    test_response = """RAID-1 writes go to both disks in mirror pair, 2x overhead. RAID-4 has parity disk bottleneck - the small write problem. Each write needs read-modify-write: 4 I/Os total (2 reads, 2 writes). RAID-5 distributes parity and can scale with more disks. Time estimates: RAID-0 250ms, RAID-1 500ms, RAID-5 1000ms, RAID-4 2000ms."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
