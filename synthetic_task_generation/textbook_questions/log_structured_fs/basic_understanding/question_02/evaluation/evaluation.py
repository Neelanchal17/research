#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Intermediate State Updates
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of LFS disk updates per operation. Key concepts that should be mentioned: - Different types of operations (create, write, delete) - Types of blocks written (data, inode, imap, checkpoint) - Understanding that -i shows intermediate state"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of operation types operation_keywords = [ ("create" in response_lower or "creation" in response_lower), ("write" in response_lower), ("delet" in response_lower or "remove" in response_lower), ] # Check for understanding of block types written block_keywords = [ ("data block" in response_lower or "data" in response_lower), ("inode" in response_lower), ("imap" in response_lower or "checkpoint" in response_lower), ("directory" in response_lower), ] # Check for understanding of intermediate state intermediate_keywords = [ ("-i" in response_lower or "intermediate" in response_lower), ("update" in response_lower or "written" in response_lower or "write" in response_lower), ] # Score based on coverage operation_score = sum(operation_keywords) / len(operation_keywords) block_score = sum(block_keywords) / len(block_keywords) intermediate_score = sum(intermediate_keywords) / len(intermediate_keywords) score = (operation_score * 0.35 + block_score * 0.45 + intermediate_score * 0.2) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Using -i shows intermediate updates. For file creation, a directory data block, parent inode, file inode, and imap chunk are written. For writes, data blocks and updated inodes are logged. Deletions update the directory and may update the inode refs. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
