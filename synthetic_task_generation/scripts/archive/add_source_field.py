#!/usr/bin/env python3
"""
Script to add "source": "LLM Generated" field to all metadata.json files.
"""

import json
import os
from pathlib import Path

def add_source_field(base_dir):
    """Add source field to all metadata.json files in the directory tree."""
    base_path = Path(base_dir)
    updated_count = 0
    error_count = 0

    # Find all metadata.json files
    for metadata_file in base_path.rglob("metadata.json"):
        try:
            # Read the existing JSON
            with open(metadata_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Add the source field
            data['source'] = 'LLM Generated'

            # Write back with nice formatting
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)

            updated_count += 1
            print(f"Updated: {metadata_file}")

        except Exception as e:
            error_count += 1
            print(f"Error processing {metadata_file}: {e}")

    print(f"\nSummary:")
    print(f"  Files updated: {updated_count}")
    print(f"  Errors: {error_count}")

if __name__ == "__main__":
    base_dir = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
    add_source_field(base_dir)
