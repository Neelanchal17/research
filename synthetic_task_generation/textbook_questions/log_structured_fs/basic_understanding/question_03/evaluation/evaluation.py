#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Predicting Final State from Commands
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of predicting LFS final state. Key concepts that should be mentioned: - Initial state structure (checkpoint, root dir, root inode, imap) - How different operations add blocks - Tracking live vs dead blocks"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of initial state initial_state_keywords = [ ("checkpoint" in response_lower or "block 0" in response_lower), ("root" in response_lower and ("inode" in response_lower or "director" in response_lower)), ("imap" in response_lower), ] # Check for understanding of operations operation_keywords = [ ("create" in response_lower), ("write" in response_lower), ("data block" in response_lower or "data" in response_lower), ("inode" in response_lower), ] # Check for understanding of state tracking tracking_keywords = [ ("live" in response_lower or "dead" in response_lower), ("version" in response_lower or "update" in response_lower or "new" in response_lower), ("pointer" in response_lower or "point" in response_lower), ] # Score based on coverage initial_score = sum(initial_state_keywords) / len(initial_state_keywords) operation_score = sum(operation_keywords) / len(operation_keywords) tracking_score = sum(tracking_keywords) / len(tracking_keywords) score = (initial_score * 0.3 + operation_score * 0.4 + tracking_score * 0.3) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Start with checkpoint at block 0, root directory data and inode, and imap. Each file create adds directory data, parent inode, file inode, and imap chunks. Writes add data blocks and new inode versions. Only the latest versions are live, earlier versions become dead garbage. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
