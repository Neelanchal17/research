#!/usr/bin/env python3
"""
Evaluation script for: LFS Simulator: Hard Links
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of hard links in LFS. Key concepts: - Hard links share the same inode - Reference count increments with each link - No new inode allocated for hard links"""
    response_lower = response.lower()
    score = 0.0  # Check for understanding of blocks written blocks_keywords = [ ("directory" in response_lower), ("inode" in response_lower), ("imap" in response_lower), ] # Check for understanding of hard link behavior link_keywords = [ ("same" in response_lower or "existing" in response_lower or "share" in response_lower), ("no new" in response_lower or "not allocat" in response_lower or "reuse" in response_lower), ("point" in response_lower), ] # Check for understanding of reference count ref_keywords = [ ("ref" in response_lower or "reference" in response_lower), ("increment" in response_lower or "increase" in response_lower or "count" in response_lower), ("1" in response_lower and "2" in response_lower and "3" in response_lower) or ("link" in response_lower), ] # Score based on coverage blocks_score = sum(blocks_keywords) / len(blocks_keywords) link_score = sum(link_keywords) / len(link_keywords) ref_score = sum(ref_keywords) / len(ref_keywords) score = (blocks_score * 0.3 + link_score * 0.35 + ref_score * 0.35) return {"score": min(1.0, score)}
    if __name__ == "__main__":  # Test with a sample response
    test_response = """ Hard links write directory data, parent inode, updated file inode, and imap. Unlike file creation, no new inode is allocated - the link points to the same existing inode. The reference count increments from 1 to 2 to 3 as links are added. """
    result = evaluate(test_response)
    print(f"Test result: {result}")
