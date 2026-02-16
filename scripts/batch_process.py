#!/usr/bin/env python3
"""
Batch processing script for Claude and OpenAI APIs.
Creates batch requests for all selected questions.
"""

import os
import sys
import json
import urllib.request
import urllib.error
import time
import importlib.util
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

# Base path for questions - Updated for your environment
BASE_DIR = Path(__file__).parent.parent
QUESTIONS_BASE = BASE_DIR / "synthetic_task_generation/generated_questions/claude-code-parsed"
OUTPUT_DIR = Path(__file__).parent / "batch_outputs"

def load_question(question_path: str) -> str:
    """Load a question from the benchmark."""
    full_path = QUESTIONS_BASE / question_path / "input.txt"
    with open(full_path) as f:
        return f.read()

def load_output_structure(question_path: str):
    """Load the output_structure.py module for a question."""
    struct_path = QUESTIONS_BASE / question_path / "output_structure.py"
    if not struct_path.exists():
        return None

    spec = importlib.util.spec_from_file_location("output_structure", struct_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["output_structure"] = module
    spec.loader.exec_module(module)
    return module.Response_structure

def get_json_schema(response_structure) -> dict:
    """Convert a pydantic model to JSON schema for API requests."""
    schema = response_structure.model_json_schema()
    # Clean up the schema for API compatibility
    if "$defs" in schema:
        del schema["$defs"]
    if "title" in schema:
        del schema["title"]
    return schema

def load_selected_questions():
    """Load selected questions list."""
    selected_file = Path(__file__).parent / "selected_questions.json"
    with open(selected_file) as f:
        return json.load(f)

# ============================================================================
# Claude Batch API
# ============================================================================

def create_claude_batch_file(questions: list) -> str:
    """Create JSONL file for Claude batch API with structured output using tools."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    batch_file = OUTPUT_DIR / "claude_batch_requests.jsonl"

    with open(batch_file, 'w') as f:
        for q_path in questions:
            question_text = load_question(q_path)
            response_structure = load_output_structure(q_path)
            schema = get_json_schema(response_structure)

            # Build tool input schema from response structure fields
            properties = {}
            required = []
            for field_name, field_info in response_structure.model_fields.items():
                field_type = field_info.annotation
                if field_type == str:
                    properties[field_name] = {"type": "string"}
                elif field_type == float:
                    properties[field_name] = {"type": "number"}
                elif field_type == int:
                    properties[field_name] = {"type": "integer"}
                else:
                    properties[field_name] = {"type": "string"}
                required.append(field_name)

            # Create tool for structured output
            tool = {
                "name": "submit_response",
                "description": "Submit the response to the question",
                "input_schema": {
                    "type": "object",
                    "properties": properties,
                    "required": required
                }
            }

            request = {
                "custom_id": q_path.replace("/", "_"),
                "params": {
                    "model": "claude-opus-4-5-20251101",
                    "max_tokens": 8192,
                    "messages": [
                        {"role": "user", "content": question_text}
                    ],
                    "tools": [tool],
                    "tool_choice": {"type": "tool", "name": "submit_response"}
                }
            }
            f.write(json.dumps(request) + "\n")

    print(f"Created Claude batch file: {batch_file}")
    print(f"  Total requests: {len(questions)}")
    return str(batch_file)

def submit_claude_batch(api_key: str, batch_file: str) -> dict:
    """Submit batch to Claude API."""
    print("\nSubmitting Claude batch...")

    # Read the batch file
    with open(batch_file, 'r') as f:
        requests = [json.loads(line) for line in f]

    url = "https://api.anthropic.com/v1/messages/batches"

    payload = {
        "requests": requests
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header("x-api-key", api_key)
    req.add_header("anthropic-version", "2023-06-01")
    req.add_header("anthropic-beta", "message-batches-2024-09-24")
    req.add_header("content-type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=300) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"  Batch created! ID: {result.get('id')}")
            print(f"  Status: {result.get('processing_status')}")
            return {"success": True, "batch": result}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"  Error: {e.code}")
        print(f"  {error_body}")
        return {"success": False, "error": error_body}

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
        return [json.loads(line) for line in content.strip().split('\n')]

# ============================================================================
# OpenAI Batch API
# ============================================================================

def create_openai_batch_file(questions: list) -> str:
    """Create JSONL file for OpenAI batch API with structured output using json_schema."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    batch_file = OUTPUT_DIR / "openai_batch_requests.jsonl"

    with open(batch_file, 'w') as f:
        for q_path in questions:
            question_text = load_question(q_path)
            response_structure = load_output_structure(q_path)

            # Build JSON schema from response structure fields
            properties = {}
            required = []
            for field_name, field_info in response_structure.model_fields.items():
                field_type = field_info.annotation
                if field_type == str:
                    properties[field_name] = {"type": "string"}
                elif field_type == float:
                    properties[field_name] = {"type": "number"}
                elif field_type == int:
                    properties[field_name] = {"type": "integer"}
                else:
                    properties[field_name] = {"type": "string"}
                required.append(field_name)

            json_schema = {
                "name": "response",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                    "additionalProperties": False
                }
            }

            request = {
                "custom_id": q_path.replace("/", "_"),
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": {
                    "model": "gpt-5.2",
                    "max_completion_tokens": 8192,
                    "messages": [
                        {"role": "user", "content": question_text}
                    ],
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": json_schema
                    }
                }
            }
            f.write(json.dumps(request) + "\n")

    print(f"Created OpenAI batch file: {batch_file}")
    print(f"  Total requests: {len(questions)}")
    return str(batch_file)

def upload_openai_file(api_key: str, batch_file: str) -> str:
    """Upload file to OpenAI for batch processing."""
    print("\nUploading file to OpenAI...")

    import mimetypes

    # Read file content
    with open(batch_file, 'rb') as f:
        file_content = f.read()

    # Create multipart form data manually
    boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'

    body = b''
    # Add purpose field
    body += f'--{boundary}\r\n'.encode()
    body += b'Content-Disposition: form-data; name="purpose"\r\n\r\n'
    body += b'batch\r\n'

    # Add file field
    body += f'--{boundary}\r\n'.encode()
    body += f'Content-Disposition: form-data; name="file"; filename="batch_requests.jsonl"\r\n'.encode()
    body += b'Content-Type: application/jsonl\r\n\r\n'
    body += file_content
    body += b'\r\n'
    body += f'--{boundary}--\r\n'.encode()

    url = "https://api.openai.com/v1/files"
    req = urllib.request.Request(url, data=body, method='POST')
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")

    try:
        with urllib.request.urlopen(req, timeout=300) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"  File uploaded! ID: {result.get('id')}")
            return result.get('id')
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"  Error: {e.code}")
        print(f"  {error_body}")
        return None

def submit_openai_batch(api_key: str, file_id: str) -> dict:
    """Submit batch to OpenAI API."""
    print("\nSubmitting OpenAI batch...")

    url = "https://api.openai.com/v1/batches"

    payload = {
        "input_file_id": file_id,
        "endpoint": "/v1/chat/completions",
        "completion_window": "24h"
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"  Batch created! ID: {result.get('id')}")
            print(f"  Status: {result.get('status')}")
            return {"success": True, "batch": result}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"  Error: {e.code}")
        print(f"  {error_body}")
        return {"success": False, "error": error_body}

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
        return [json.loads(line) for line in content.strip().split('\n')]

# ============================================================================
# Main
# ============================================================================

def main():
    print("=" * 60)
    print("Batch Processing for Selected Questions")
    print("=" * 60)

    # Load API keys
    keys = load_api_keys()
    anthropic_key = keys.get("ANTHROPIC_API_KEY")
    openai_key = keys.get("OPENAI_API_KEY")

    # Load selected questions
    selected = load_selected_questions()
    questions = selected["questions"]
    print(f"\nTotal questions: {len(questions)}")

    # Create batch files
    print("\n" + "-" * 60)
    print("Creating batch request files...")
    print("-" * 60)

    claude_batch_file = create_claude_batch_file(questions)
    openai_batch_file = create_openai_batch_file(questions)

    # Submit batches
    print("\n" + "-" * 60)
    print("Submitting batches...")
    print("-" * 60)

    # Claude batch
    claude_result = submit_claude_batch(anthropic_key, claude_batch_file)

    # OpenAI batch
    openai_file_id = upload_openai_file(openai_key, openai_batch_file)
    if openai_file_id:
        openai_result = submit_openai_batch(openai_key, openai_file_id)
    else:
        openai_result = {"success": False, "error": "File upload failed"}

    # Save batch info
    batch_info = {
        "timestamp": datetime.now().isoformat(),
        "total_questions": len(questions),
        "claude": {
            "batch_file": claude_batch_file,
            "result": claude_result
        },
        "openai": {
            "batch_file": openai_batch_file,
            "file_id": openai_file_id,
            "result": openai_result
        }
    }

    info_file = OUTPUT_DIR / "batch_info.json"
    with open(info_file, 'w') as f:
        json.dump(batch_info, f, indent=2, default=str)

    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Claude batch: {'SUCCESS' if claude_result.get('success') else 'FAILED'}")
    if claude_result.get('success'):
        print(f"  Batch ID: {claude_result['batch'].get('id')}")
    print(f"OpenAI batch: {'SUCCESS' if openai_result.get('success') else 'FAILED'}")
    if openai_result.get('success'):
        print(f"  Batch ID: {openai_result['batch'].get('id')}")
    print(f"\nBatch info saved to: {info_file}")
    print("\nUse check_batch_status.py to monitor progress.")

if __name__ == "__main__":
    main()
