#!/usr/bin/env python3
"""
Script to modify new_feature_development questions to add:
1. Open-ended design (algorithm choice)
2. Performance-based evaluation metrics (efficiency, fairness, etc.)

This script provides templates and helpers for modifying questions.
"""

import os
import json
from pathlib import Path

BASE_PATH = Path("/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed")

# Define metrics templates for each topic
TOPIC_METRICS = {
    "hard_disk_drives": {
        "efficiency": "How quickly requests are served (throughput, latency)",
        "fairness": "No request starves, bounded wait time",
        "accuracy": "Correctness of computed values",
        "weights": {"efficiency": 0.4, "fairness": 0.3, "correctness": 0.3}
    },
    "flash_ssd": {
        "efficiency": "Write amplification, throughput",
        "endurance": "Wear leveling, erase count variance",
        "reliability": "Data durability, crash recovery",
        "weights": {"efficiency": 0.4, "endurance": 0.3, "correctness": 0.3}
    },
    "raid": {
        "reliability": "Fault tolerance (survive N failures)",
        "efficiency": "Read/write performance, storage utilization",
        "consistency": "Data consistency across mirrors",
        "weights": {"reliability": 0.4, "efficiency": 0.3, "correctness": 0.3}
    },
    "distributed_fs": {
        "consistency": "Cache coherence, consistency latency",
        "performance": "Throughput, latency",
        "fault_tolerance": "Survive node failures",
        "weights": {"consistency": 0.4, "performance": 0.3, "correctness": 0.3}
    },
    "crash_consistency": {
        "durability": "Data survives crash",
        "recovery": "Recovery time",
        "overhead": "Write amplification from journaling",
        "weights": {"durability": 0.4, "overhead": 0.3, "correctness": 0.3}
    },
    "data_integrity": {
        "detection": "Catches corruption accurately",
        "false_positive": "Doesn't falsely report corruption",
        "overhead": "Computation/space cost",
        "weights": {"detection": 0.4, "overhead": 0.3, "correctness": 0.3}
    },
    "file_system_api": {
        "correctness": "Operations work correctly",
        "performance": "Operation latency",
        "scalability": "Handles many files/operations",
        "weights": {"performance": 0.4, "scalability": 0.3, "correctness": 0.3}
    },
    "file_system_implementation": {
        "space_efficiency": "Fragmentation, utilization",
        "performance": "Read/write/seek times",
        "scalability": "Large files/directories",
        "weights": {"space_efficiency": 0.4, "performance": 0.3, "correctness": 0.3}
    },
    "fast_file_system": {
        "locality": "Cylinder group utilization",
        "performance": "Sequential/random access",
        "fragmentation": "Block allocation efficiency",
        "weights": {"locality": 0.4, "performance": 0.3, "correctness": 0.3}
    },
    "log_structured_fs": {
        "write_amplification": "From garbage collection",
        "cleaning_efficiency": "Live data copied during GC",
        "space_efficiency": "Utilization",
        "weights": {"write_amplification": 0.4, "cleaning_efficiency": 0.3, "correctness": 0.3}
    },
    "io_devices": {
        "throughput": "Operations per second",
        "latency": "Average/p99 latency",
        "cpu_efficiency": "Cycles per operation",
        "weights": {"throughput": 0.4, "latency": 0.3, "correctness": 0.3}
    }
}


def get_all_new_feature_questions():
    """Get all new_feature_development question paths."""
    questions = []
    for topic_dir in BASE_PATH.iterdir():
        if not topic_dir.is_dir():
            continue
        new_feat_dir = topic_dir / "new_feature_development"
        if new_feat_dir.exists():
            for q_dir in sorted(new_feat_dir.iterdir()):
                if q_dir.is_dir() and q_dir.name.startswith("question_"):
                    questions.append({
                        "topic": topic_dir.name,
                        "question": q_dir.name,
                        "path": q_dir
                    })
    return questions


def read_input_txt(question_path):
    """Read the input.txt file for a question."""
    input_file = question_path / "input.txt"
    if input_file.exists():
        return input_file.read_text()
    return None


def read_evaluate_py(question_path):
    """Read the evaluate.py file for a question."""
    eval_file = question_path / "evaluate.py"
    if eval_file.exists():
        return eval_file.read_text()
    return None


def get_metrics_for_topic(topic):
    """Get the metrics template for a topic."""
    return TOPIC_METRICS.get(topic, {
        "efficiency": "General efficiency",
        "correctness": "Correct behavior",
        "weights": {"efficiency": 0.5, "correctness": 0.5}
    })


def generate_evaluation_criteria_text(topic):
    """Generate evaluation criteria text for input.txt."""
    metrics = get_metrics_for_topic(topic)
    weights = metrics.get("weights", {})

    lines = ["## Evaluation Criteria\n\nYour implementation will be evaluated on:\n"]

    for i, (metric, weight) in enumerate(weights.items(), 1):
        desc = metrics.get(metric, metric)
        pct = int(weight * 100)
        lines.append(f"{i}. **{metric.replace('_', ' ').title()} ({pct}%)**: {desc}\n")

    return "\n".join(lines)


def main():
    """List all questions and their topics."""
    questions = get_all_new_feature_questions()

    print(f"Found {len(questions)} new_feature_development questions\n")

    # Group by topic
    by_topic = {}
    for q in questions:
        topic = q["topic"]
        if topic not in by_topic:
            by_topic[topic] = []
        by_topic[topic].append(q)

    for topic, qs in sorted(by_topic.items()):
        print(f"\n{topic}: {len(qs)} questions")
        metrics = get_metrics_for_topic(topic)
        print(f"  Metrics: {list(metrics.get('weights', {}).keys())}")


if __name__ == "__main__":
    main()
