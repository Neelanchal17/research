#!/usr/bin/env python3
"""
Plot Score Distribution (CDF) by Topic from batch_test_results.json

Usage:
    python plot_score_cdf.py

Output:
    score.pdf - A 3x4 grid of CDF plots (11 topics + 1 combined view)
"""

import json
import numpy as np
import matplotlib.pyplot as plt
import os

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(SCRIPT_DIR, '..', 'batch_test_results.json')
OUTPUT_FILE = os.path.join(SCRIPT_DIR, 'score.pdf')

def main():
    # Load data
    with open(INPUT_FILE, 'r') as f:
        data = json.load(f)

    # Group scores by topic
    topic_scores = {}
    for question_path, result in data['questions'].items():
        parts = question_path.split('/')
        topic = parts[0]

        if topic not in topic_scores:
            topic_scores[topic] = []
        topic_scores[topic].append(result['max'])

    # Create a 3x4 subplot grid (11 topics + 1 combined)
    fig, axes = plt.subplots(3, 4, figsize=(16, 12))
    axes = axes.flatten()

    sorted_topics = sorted(topic_scores.keys())

    # Plot each topic
    for i, topic in enumerate(sorted_topics):
        ax = axes[i]
        scores = np.array(topic_scores[topic])
        sorted_scores = np.sort(scores)
        cdf = np.arange(1, len(sorted_scores) + 1) / len(sorted_scores)

        # Plot line and scatter points
        ax.plot(sorted_scores, cdf, linewidth=2, color='steelblue', zorder=1)
        ax.scatter(sorted_scores, cdf, s=15, color='steelblue', alpha=0.6, zorder=2)

        ax.set_xlabel('Score', fontsize=9)
        ax.set_ylabel('CDF', fontsize=9)
        ax.set_title(topic.replace('_', ' ').title(), fontsize=10, fontweight='bold')
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.grid(True, alpha=0.3)

        # Add statistics
        avg_score = np.mean(scores)
        pass_rate = np.sum(scores > 0) / len(scores)
        ax.axvline(avg_score, color='red', linestyle='--', linewidth=1.5)

        # Add text box with stats
        stats_text = f'N={len(scores)}\nMean={avg_score:.2f}\nPass={pass_rate*100:.1f}%'
        ax.text(0.97, 0.03, stats_text, transform=ax.transAxes, fontsize=8,
                verticalalignment='bottom', horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.7))

    # Last subplot: combined view
    ax = axes[11]
    colors = plt.cm.tab10(np.linspace(0, 1, len(topic_scores)))

    for i, topic in enumerate(sorted_topics):
        scores = np.array(topic_scores[topic])
        sorted_scores = np.sort(scores)
        cdf = np.arange(1, len(sorted_scores) + 1) / len(sorted_scores)
        ax.plot(sorted_scores, cdf, linewidth=1.5, label=topic.replace('_', ' '), color=colors[i])
        ax.scatter(sorted_scores, cdf, s=8, color=colors[i], alpha=0.5)

    ax.set_xlabel('Score', fontsize=9)
    ax.set_ylabel('CDF', fontsize=9)
    ax.set_title('All Topics Combined', fontsize=10, fontweight='bold')
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='lower right', fontsize=6)

    plt.suptitle(f'Score Distribution (CDF) by Topic\nModel: {data["model"]}',
                 fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(OUTPUT_FILE, format='pdf', dpi=300, bbox_inches='tight')
    plt.close()

    print(f"Saved: {OUTPUT_FILE}")

if __name__ == '__main__':
    main()
