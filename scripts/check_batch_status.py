#!/usr/bin/env python3
"""
Check batch status and download results when complete.
"""

import os
import json
import urllib.request
import urllib.error
import time
from pathlib import Path
from datetime import datetime

# Load API keys
def load_api_keys():
    keys_file = Path(__file__).parent / ".api_keys"
    keys = {}
    with open(keys_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                keys[key] = value
    return keys

OUTPUT_DIR = Path(__file__).parent / "batch_outputs"

def check_claude_batch_status(api_key: str, batch_id: str) -> dict:
    """Check status of a Claude batch."""
    url = f"https://api.anthropic.com/v1/messages/batches/{batch_id}"

    req = urllib.request.Request(url, method='GET')
    req.add_header("x-api-key", api_key)
    req.add_header("anthropic-version", "2023-06-01")
    req.add_header("anthropic-beta", "message-batches-2024-09-24")

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode('utf-8')}

def download_claude_results(api_key: str, results_url: str) -> list:
    """Download results from Claude batch."""
    req = urllib.request.Request(results_url, method='GET')
    req.add_header("x-api-key", api_key)
    req.add_header("anthropic-version", "2023-06-01")
    req.add_header("anthropic-beta", "message-batches-2024-09-24")

    with urllib.request.urlopen(req, timeout=300) as response:
        content = response.read().decode('utf-8')
        return [json.loads(line) for line in content.strip().split('\n') if line]

def check_openai_batch_status(api_key: str, batch_id: str) -> dict:
    """Check status of an OpenAI batch."""
    url = f"https://api.openai.com/v1/batches/{batch_id}"

    req = urllib.request.Request(url, method='GET')
    req.add_header("Authorization", f"Bearer {api_key}")

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode('utf-8')}

def download_openai_results(api_key: str, file_id: str) -> list:
    """Download results from OpenAI batch."""
    url = f"https://api.openai.com/v1/files/{file_id}/content"

    req = urllib.request.Request(url, method='GET')
    req.add_header("Authorization", f"Bearer {api_key}")

    with urllib.request.urlopen(req, timeout=300) as response:
        content = response.read().decode('utf-8')
        return [json.loads(line) for line in content.strip().split('\n') if line]

def main():
    print("=" * 60)
    print("Batch Status Check")
    print("=" * 60)

    # Load API keys
    keys = load_api_keys()
    anthropic_key = keys.get("ANTHROPIC_API_KEY")
    openai_key = keys.get("OPENAI_API_KEY")

    # Load batch info
    info_file = OUTPUT_DIR / "batch_info.json"
    if not info_file.exists():
        print("No batch_info.json found. Run batch_process.py first.")
        return

    with open(info_file) as f:
        batch_info = json.load(f)

    print(f"\nBatch submitted: {batch_info['timestamp']}")
    print(f"Total questions: {batch_info['total_questions']}")

    # Check Claude batch
    print("\n" + "-" * 60)
    print("Claude Batch Status")
    print("-" * 60)

    claude_info = batch_info.get("claude", {})
    if claude_info.get("result", {}).get("success"):
        batch_id = claude_info["result"]["batch"]["id"]
        status = check_claude_batch_status(anthropic_key, batch_id)

        if "error" in status:
            print(f"  Error: {status['error']}")
        else:
            print(f"  Batch ID: {batch_id}")
            print(f"  Status: {status.get('processing_status')}")

            counts = status.get('request_counts', {})
            print(f"  Processing: {counts.get('processing', 0)}")
            print(f"  Succeeded: {counts.get('succeeded', 0)}")
            print(f"  Errored: {counts.get('errored', 0)}")
            print(f"  Canceled: {counts.get('canceled', 0)}")
            print(f"  Expired: {counts.get('expired', 0)}")

            if status.get('processing_status') == 'ended':
                results_url = status.get('results_url')
                if results_url:
                    print("\n  Downloading results...")
                    results = download_claude_results(anthropic_key, results_url)
                    output_file = OUTPUT_DIR / "claude_results.jsonl"
                    with open(output_file, 'w') as f:
                        for r in results:
                            f.write(json.dumps(r) + "\n")
                    print(f"  Results saved to: {output_file}")
                    print(f"  Total results: {len(results)}")
    else:
        print("  Claude batch was not submitted successfully.")

    # Check OpenAI batch
    print("\n" + "-" * 60)
    print("OpenAI Batch Status")
    print("-" * 60)

    openai_info = batch_info.get("openai", {})
    if openai_info.get("result", {}).get("success"):
        batch_id = openai_info["result"]["batch"]["id"]
        status = check_openai_batch_status(openai_key, batch_id)

        if "error" in status:
            print(f"  Error: {status['error']}")
        else:
            print(f"  Batch ID: {batch_id}")
            print(f"  Status: {status.get('status')}")

            counts = status.get('request_counts', {})
            print(f"  Total: {counts.get('total', 0)}")
            print(f"  Completed: {counts.get('completed', 0)}")
            print(f"  Failed: {counts.get('failed', 0)}")

            if status.get('status') == 'completed':
                output_file_id = status.get('output_file_id')
                if output_file_id:
                    print("\n  Downloading results...")
                    results = download_openai_results(openai_key, output_file_id)
                    output_file = OUTPUT_DIR / "openai_results.jsonl"
                    with open(output_file, 'w') as f:
                        for r in results:
                            f.write(json.dumps(r) + "\n")
                    print(f"  Results saved to: {output_file}")
                    print(f"  Total results: {len(results)}")
    else:
        print("  OpenAI batch was not submitted successfully.")

    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
