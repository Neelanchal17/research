#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 10: Integrity Dashboard
Evaluates feature design response for integrity monitoring dashboard.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

# Key concepts that should be covered
METRICS_KEYWORDS = [
    'metric', 'statistic', 'corruption', 'count', 'rate', 'history',
    'trend', 'overview', 'total', 'percentage', 'scrub'
]

INSIGHT_KEYWORDS = [
    'recommend', 'action', 'insight', 'suggest', 'alert', 'notification',
    'warning', 'severity', 'priority'
]

HEALTH_KEYWORDS = [
    'health', 'score', 'status', 'factor', 'calculate', 'weight',
    'rating', 'grade', 'quality'
]

ALERT_KEYWORDS = [
    'alert', 'notify', 'threshold', 'trigger', 'event', 'incident',
    'escalat', 'acknowledge', 'resolve'
]

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the feature design response.code."""
    response_lower = response.code.lower()

    results = {
        "metrics_covered": False,
        "insight_covered": False,
        "health_covered": False,
        "alert_covered": False,
        "metrics_keywords_found": [],
        "insight_keywords_found": [],
        "health_keywords_found": [],
        "alert_keywords_found": []
    }

    # Check comprehensive metrics (30%)
    for keyword in METRICS_KEYWORDS:
        if keyword in response_lower:
            results["metrics_keywords_found"].append(keyword)
    results["metrics_covered"] = len(results["metrics_keywords_found"]) >= 3
    metrics_score = 0.3 if results["metrics_covered"] else (
        0.15 if len(results["metrics_keywords_found"]) >= 1 else 0.0
    )

    # Check actionable insights (30%)
    for keyword in INSIGHT_KEYWORDS:
        if keyword in response_lower:
            results["insight_keywords_found"].append(keyword)
    results["insight_covered"] = len(results["insight_keywords_found"]) >= 2
    insight_score = 0.3 if results["insight_covered"] else (
        0.15 if len(results["insight_keywords_found"]) >= 1 else 0.0
    )

    # Check health scoring (20%)
    for keyword in HEALTH_KEYWORDS:
        if keyword in response_lower:
            results["health_keywords_found"].append(keyword)
    results["health_covered"] = len(results["health_keywords_found"]) >= 2
    health_score = 0.2 if results["health_covered"] else (
        0.1 if len(results["health_keywords_found"]) >= 1 else 0.0
    )

    # Check alert management (20%)
    for keyword in ALERT_KEYWORDS:
        if keyword in response_lower:
            results["alert_keywords_found"].append(keyword)
    results["alert_covered"] = len(results["alert_keywords_found"]) >= 1
    alert_score = 0.2 if results["alert_covered"] else 0.0

    final_score = metrics_score + insight_score + health_score + alert_score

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
