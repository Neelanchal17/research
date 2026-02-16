#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 6: Memory Protection Integration
Evaluates feature design response for memory protection.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

# Key concepts that should be covered
MEMORY_PROTECTION_KEYWORDS = [
    'memory', 'buffer', 'protect', 'bit flip', 'ram', 'resident',
    'in-memory', 'checksum', 'verify'
]

DISK_INTEGRATION_KEYWORDS = [
    'disk', 'integrat', 'read', 'write', 'storage', 'persist',
    'disk_checksum', 'prepare'
]

PERFORMANCE_KEYWORDS = [
    'overhead', 'lightweight', 'fast', 'xxhash', 'cpu', 'cost',
    'efficient', 'minimal'
]

ERROR_HANDLING_KEYWORDS = [
    'error', 'corrupt', 'exception', 'handle', 'detect', 'recover',
    'raise', 'invalid'
]

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the feature design response.code."""
    response_lower = response.code.lower()

    results = {
        "memory_protection_covered": False,
        "disk_integration_covered": False,
        "performance_covered": False,
        "error_handling_covered": False,
        "memory_keywords_found": [],
        "disk_keywords_found": [],
        "performance_keywords_found": [],
        "error_keywords_found": []
    }

    # Check memory protection design (30%)
    for keyword in MEMORY_PROTECTION_KEYWORDS:
        if keyword in response_lower:
            results["memory_keywords_found"].append(keyword)
    results["memory_protection_covered"] = len(results["memory_keywords_found"]) >= 3
    memory_score = 0.3 if results["memory_protection_covered"] else (
        0.15 if len(results["memory_keywords_found"]) >= 1 else 0.0
    )

    # Check disk integration (25%)
    for keyword in DISK_INTEGRATION_KEYWORDS:
        if keyword in response_lower:
            results["disk_keywords_found"].append(keyword)
    results["disk_integration_covered"] = len(results["disk_keywords_found"]) >= 2
    disk_score = 0.25 if results["disk_integration_covered"] else (
        0.12 if len(results["disk_keywords_found"]) >= 1 else 0.0
    )

    # Check performance overhead (25%)
    for keyword in PERFORMANCE_KEYWORDS:
        if keyword in response_lower:
            results["performance_keywords_found"].append(keyword)
    results["performance_covered"] = len(results["performance_keywords_found"]) >= 2
    perf_score = 0.25 if results["performance_covered"] else (
        0.12 if len(results["performance_keywords_found"]) >= 1 else 0.0
    )

    # Check error handling (20%)
    for keyword in ERROR_HANDLING_KEYWORDS:
        if keyword in response_lower:
            results["error_keywords_found"].append(keyword)
    results["error_handling_covered"] = len(results["error_keywords_found"]) >= 2
    error_score = 0.2 if results["error_handling_covered"] else (
        0.1 if len(results["error_keywords_found"]) >= 1 else 0.0
    )

    final_score = memory_score + disk_score + perf_score + error_score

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
