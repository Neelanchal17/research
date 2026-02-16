#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 5: Checksum Versioning
Evaluates feature design response for checksum versioning.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

# Key concepts that should be covered
VERSION_TAGGING_KEYWORDS = [
    'version', 'tag', 'algorithm', 'crc', 'xxhash', 'blake',
    'identifier', 'type', 'format'
]

MIGRATION_KEYWORDS = [
    'migrat', 'upgrade', 'convert', 'online', 'gradual',
    'background', 'transition', 'roll'
]

BACKWARD_COMPAT_KEYWORDS = [
    'backward', 'compatible', 'old', 'legacy', 'read', 'support',
    'existing', 'previous'
]

EXTENSIBILITY_KEYWORDS = [
    'extensib', 'future', 'new', 'add', 'plugin', 'registry',
    'forward', 'flexible'
]

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the feature design response.code."""
    response_lower = response.code.lower()

    results = {
        "version_tagging_covered": False,
        "migration_covered": False,
        "backward_compat_covered": False,
        "extensibility_covered": False,
        "version_keywords_found": [],
        "migration_keywords_found": [],
        "backward_keywords_found": [],
        "extensibility_keywords_found": []
    }

    # Check version tagging (30%)
    for keyword in VERSION_TAGGING_KEYWORDS:
        if keyword in response_lower:
            results["version_keywords_found"].append(keyword)
    results["version_tagging_covered"] = len(results["version_keywords_found"]) >= 3
    version_score = 0.3 if results["version_tagging_covered"] else (
        0.15 if len(results["version_keywords_found"]) >= 1 else 0.0
    )

    # Check migration strategy (30%)
    for keyword in MIGRATION_KEYWORDS:
        if keyword in response_lower:
            results["migration_keywords_found"].append(keyword)
    results["migration_covered"] = len(results["migration_keywords_found"]) >= 2
    migration_score = 0.3 if results["migration_covered"] else (
        0.15 if len(results["migration_keywords_found"]) >= 1 else 0.0
    )

    # Check backward compatibility (20%)
    for keyword in BACKWARD_COMPAT_KEYWORDS:
        if keyword in response_lower:
            results["backward_keywords_found"].append(keyword)
    results["backward_compat_covered"] = len(results["backward_keywords_found"]) >= 2
    compat_score = 0.2 if results["backward_compat_covered"] else (
        0.1 if len(results["backward_keywords_found"]) >= 1 else 0.0
    )

    # Check extensibility (20%)
    for keyword in EXTENSIBILITY_KEYWORDS:
        if keyword in response_lower:
            results["extensibility_keywords_found"].append(keyword)
    results["extensibility_covered"] = len(results["extensibility_keywords_found"]) >= 1
    extend_score = 0.2 if results["extensibility_covered"] else 0.0

    final_score = version_score + migration_score + compat_score + extend_score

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
