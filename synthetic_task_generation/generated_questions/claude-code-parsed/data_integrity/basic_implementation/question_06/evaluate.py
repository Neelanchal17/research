#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 11: Multi-Version Integrity
Evaluates feature design response for multi-version integrity tracking.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

# Key concepts that should be covered
VERSION_KEYWORDS = [
    'version', 'history', 'track', 'record', 'store', 'timestamp',
    'multiple', 'snapshot', 'revision'
]

CORRUPTION_TIMELINE_KEYWORDS = [
    'corruption', 'timeline', 'point', 'when', 'identify', 'occurred',
    'detect', 'find', 'compare', 'since'
]

STORAGE_KEYWORDS = [
    'storage', 'efficient', 'trim', 'limit', 'max', 'prune',
    'dedup', 'compact', 'overhead', 'metadata'
]

RECOVERY_KEYWORDS = [
    'recover', 'rollback', 'restore', 'last good', 'revert',
    'previous', 'undo', 'good version'
]

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the feature design response.code."""
    response_lower = response.code.lower()

    results = {
        "version_covered": False,
        "timeline_covered": False,
        "storage_covered": False,
        "recovery_covered": False,
        "version_keywords_found": [],
        "timeline_keywords_found": [],
        "storage_keywords_found": [],
        "recovery_keywords_found": []
    }

    # Check version tracking design (30%)
    for keyword in VERSION_KEYWORDS:
        if keyword in response_lower:
            results["version_keywords_found"].append(keyword)
    results["version_covered"] = len(results["version_keywords_found"]) >= 3
    version_score = 0.3 if results["version_covered"] else (
        0.15 if len(results["version_keywords_found"]) >= 1 else 0.0
    )

    # Check corruption timeline identification (30%)
    for keyword in CORRUPTION_TIMELINE_KEYWORDS:
        if keyword in response_lower:
            results["timeline_keywords_found"].append(keyword)
    results["timeline_covered"] = len(results["timeline_keywords_found"]) >= 2
    timeline_score = 0.3 if results["timeline_covered"] else (
        0.15 if len(results["timeline_keywords_found"]) >= 1 else 0.0
    )

    # Check storage efficiency (20%)
    for keyword in STORAGE_KEYWORDS:
        if keyword in response_lower:
            results["storage_keywords_found"].append(keyword)
    results["storage_covered"] = len(results["storage_keywords_found"]) >= 2
    storage_score = 0.2 if results["storage_covered"] else (
        0.1 if len(results["storage_keywords_found"]) >= 1 else 0.0
    )

    # Check recovery capability (20%)
    for keyword in RECOVERY_KEYWORDS:
        if keyword in response_lower:
            results["recovery_keywords_found"].append(keyword)
    results["recovery_covered"] = len(results["recovery_keywords_found"]) >= 1
    recovery_score = 0.2 if results["recovery_covered"] else 0.0

    final_score = version_score + timeline_score + storage_score + recovery_score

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
