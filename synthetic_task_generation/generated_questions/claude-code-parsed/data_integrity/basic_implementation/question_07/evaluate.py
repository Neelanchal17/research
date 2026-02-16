#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 12: Distributed Integrity Consensus
Evaluates feature design response for distributed integrity consensus.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

# Key concepts that should be covered
CONSENSUS_KEYWORDS = [
    'consensus', 'quorum', 'majority', 'agree', 'vote', 'replicas',
    'nodes', 'distributed', 'gather', 'collect'
]

CONFLICT_KEYWORDS = [
    'conflict', 'resolve', 'disagree', 'mismatch', 'differ',
    'merkle', 'proof', 'verify', 'arbitrat'
]

BYZANTINE_KEYWORDS = [
    'byzantine', 'malicious', 'lying', 'fault', 'toleran',
    'untrusted', 'adversar', 'corrupt node', 'signed'
]

REPAIR_KEYWORDS = [
    'repair', 'fix', 'push', 'sync', 'propagat', 'replicate',
    'restore', 'correct', 'update', 'heal'
]

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the feature design response.code."""
    response_lower = response.code.lower()

    results = {
        "consensus_covered": False,
        "conflict_covered": False,
        "byzantine_covered": False,
        "repair_covered": False,
        "consensus_keywords_found": [],
        "conflict_keywords_found": [],
        "byzantine_keywords_found": [],
        "repair_keywords_found": []
    }

    # Check consensus algorithm (35%)
    for keyword in CONSENSUS_KEYWORDS:
        if keyword in response_lower:
            results["consensus_keywords_found"].append(keyword)
    results["consensus_covered"] = len(results["consensus_keywords_found"]) >= 3
    consensus_score = 0.35 if results["consensus_covered"] else (
        0.17 if len(results["consensus_keywords_found"]) >= 1 else 0.0
    )

    # Check conflict resolution (25%)
    for keyword in CONFLICT_KEYWORDS:
        if keyword in response_lower:
            results["conflict_keywords_found"].append(keyword)
    results["conflict_covered"] = len(results["conflict_keywords_found"]) >= 2
    conflict_score = 0.25 if results["conflict_covered"] else (
        0.12 if len(results["conflict_keywords_found"]) >= 1 else 0.0
    )

    # Check Byzantine tolerance (20%)
    for keyword in BYZANTINE_KEYWORDS:
        if keyword in response_lower:
            results["byzantine_keywords_found"].append(keyword)
    results["byzantine_covered"] = len(results["byzantine_keywords_found"]) >= 1
    byzantine_score = 0.2 if results["byzantine_covered"] else 0.0

    # Check repair mechanism (20%)
    for keyword in REPAIR_KEYWORDS:
        if keyword in response_lower:
            results["repair_keywords_found"].append(keyword)
    results["repair_covered"] = len(results["repair_keywords_found"]) >= 1
    repair_score = 0.2 if results["repair_covered"] else 0.0

    final_score = consensus_score + conflict_score + byzantine_score + repair_score

    _score = final_score
    _passed = _score >= 0.5
    _detailed = {
        "score": final_score,
        **results
    }
    return (_passed, _detailed, _score, None)




if __name__ == "__main__":
    # Test placeholder
    pass
