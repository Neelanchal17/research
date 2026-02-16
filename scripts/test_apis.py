#!/usr/bin/env python3
"""
Test script to verify Claude and OpenAI APIs work before batch processing.
"""

import os
import json
import urllib.request
import urllib.error
from pathlib import Path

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

# Base path for questions
# Updated path for your environment
BASE_DIR = Path(__file__).parent.parent
QUESTIONS_BASE = BASE_DIR / "synthetic_task_generation/generated_questions/claude-code-parsed"

def load_question(question_path: str) -> str:
    """Load a question from the benchmark."""
    full_path = QUESTIONS_BASE / question_path / "input.txt"
    with open(full_path) as f:
        return f.read()

def test_claude_api(api_key: str, question: str) -> dict:
    """Test Claude API with a single question."""
    print("Testing Claude API (claude-opus-4-5-20251101)...")

    url = "https://api.anthropic.com/v1/messages"

    payload = {
        "model": "claude-opus-4-5-20251101",
        "max_tokens": 8192,
        "messages": [
            {"role": "user", "content": question}
        ]
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header("x-api-key", api_key)
    req.add_header("anthropic-version", "2023-06-01")
    req.add_header("content-type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"  Success! Response length: {len(result['content'][0]['text'])} chars")
            print(f"  Usage: {result.get('usage', {})}")
            return {"success": True, "response": result}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"  Error: {e.code}")
        print(f"  {error_body}")
        return {"success": False, "error": error_body}
    except Exception as e:
        print(f"  Error: {e}")
        return {"success": False, "error": str(e)}

def test_openai_api(api_key: str, question: str) -> dict:
    """Test OpenAI API with a single question."""
    print("Testing OpenAI API (gpt-5.2)...")

    url = "https://api.openai.com/v1/chat/completions"

    payload = {
        "model": "gpt-5.2",
        "max_completion_tokens": 8192,
        "messages": [
            {"role": "user", "content": question}
        ]
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"  Success! Response length: {len(result['choices'][0]['message']['content'])} chars")
            print(f"  Usage: {result.get('usage', {})}")
            return {"success": True, "response": result}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"  Error: {e.code}")
        print(f"  {error_body}")
        return {"success": False, "error": error_body}
    except Exception as e:
        print(f"  Error: {e}")
        return {"success": False, "error": str(e)}

def main():
    print("=" * 60)
    print("API Verification Test")
    print("=" * 60)

    # Load API keys
    keys = load_api_keys()
    anthropic_key = keys.get("ANTHROPIC_API_KEY")
    openai_key = keys.get("OPENAI_API_KEY")

    if not anthropic_key or not openai_key:
        print("Error: API keys not found!")
        return

    print(f"Anthropic key: {anthropic_key[:20]}...")
    print(f"OpenAI key: {openai_key[:20]}...")

    # Load first question from selected questions
    selected_file = Path(__file__).parent / "selected_questions.json"
    with open(selected_file) as f:
        selected = json.load(f)

    first_question_path = selected["questions"][0]
    print(f"\nLoading question: {first_question_path}")

    question_text = load_question(first_question_path)
    print(f"Question length: {len(question_text)} chars")
    print("-" * 60)

    # Test Claude API
    claude_result = test_claude_api(anthropic_key, question_text)

    print("-" * 60)

    # Test OpenAI API
    openai_result = test_openai_api(openai_key, question_text)

    print("=" * 60)
    print("Summary:")
    print(f"  Claude API: {'PASS' if claude_result['success'] else 'FAIL'}")
    print(f"  OpenAI API: {'PASS' if openai_result['success'] else 'FAIL'}")
    print("=" * 60)

    # Save results
    results = {
        "claude": claude_result,
        "openai": openai_result
    }

    output_file = Path(__file__).parent / "api_test_results.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    main()
