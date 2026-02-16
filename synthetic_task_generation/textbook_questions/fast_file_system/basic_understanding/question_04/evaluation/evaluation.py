#!/usr/bin/env python3
"""
Evaluation script for: FFS Manyfiles Allocation Policy
"""


def evaluate(response: str) -> dict:
    """Evaluate understanding of FFS allocation policies. Key concepts: 1. Files are placed in same group as parent directory 2. Directories are placed in groups with most free inodes 3. This clusters related files while spreading directories"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding files go in parent's group
    if any(
        term in response_lower
        for term in ["parent", "same group", "parent directory", "near parent"]
    ):
        score += (
            1.0  # Check for understanding directories go to group with most free inodes
        )
    if any(
        term in response_lower
        for term in ["most free", "free inodes", "spread director", "different group"]
    ):
        score += 1.0  # Check for understanding of clustering by directory
    if any(
        term in response_lower
        for term in ["cluster", "together", "locality", "same group as"]
    ):
        score += 1.0  # Check for specific mention of the groups (group 0 for root files, different for subdirs)
    if any(
        term in response_lower
        for term in ["group 0", "root", "/j", "/t", "subdirector"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = """FFS places files in the same group as their parent directory. Directories are placed in groups with the most free inodes to spread them out. So files /a-/i are in group 0 with root, while /j and /t go to different groups."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
